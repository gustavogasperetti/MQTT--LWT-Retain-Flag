# Projeto MQTT: Last Will and Testament (LWT) + Retain Flag

> Demonstração prática com Python (`paho-mqtt`) e Eclipse Mosquitto  
> **Foco:** Confiabilidade e sincronização de estado em sistemas IoT

---

Alunos:  
Gustavo Leite Gasperetti - 1961675  
Eduardo Vinicius dos Santos Menezes - 1959642 

## 📋 Índice

1. [Last Will and Testament (LWT)](#-last-will-and-testament-lwt)
2. [Retain Flag](#-retain-flag)
3. [Estrutura do Projeto](#-estrutura-do-projeto)
4. [Pré-requisitos](#-pré-requisitos)
5. [Passo a Passo de Execução](#-passo-a-passo-de-execução)
6. [O que Observar nos Terminais](#-o-que-observar-nos-terminais)

---

## 🪦 Last Will and Testament (LWT)

### O que é?

O **Last Will and Testament** é um mecanismo nativo do protocolo MQTT que permite a um cliente registrar, **no momento da conexão**, uma mensagem que o broker enviará automaticamente em seu nome caso ele se desconecte de forma **inesperada e silenciosa**.

O nome é uma analogia direta ao testamento jurídico: você declara "se eu morrer de repente, execute estas instruções".

### Como funciona tecnicamente?

Quando um cliente MQTT chama `will_set()` e depois `connect()`, o broker armazena internamente o "testamento":

```
Cliente → CONNECT (contendo: will_topic, will_payload, will_qos, will_retain)
Broker  → Armazena o testamento vinculado a este cliente
```

O broker **aciona o LWT** apenas quando detecta uma desconexão anormal, especificamente quando:

| Cenário | Explicação |
|---|---|
| **Queda de energia** | O processo morre sem enviar o pacote `DISCONNECT` |
| **Perda de rede** | O keep-alive (heartbeat) expira sem resposta do cliente |
| **Crash do processo** | `os._exit()`, `SIGKILL`, travamento do SO |
| **Timeout de keep-alive** | Broker não recebe `PINGREQ` dentro do intervalo configurado |

O broker **NÃO aciona** o LWT em desconexões limpas (`client.disconnect()`), pois nesse caso o cliente envia explicitamente um pacote `DISCONNECT`.

### Quando usar LWT em sistemas reais?

O LWT resolve um problema crítico em IoT: **como saber que um dispositivo caiu se ele não consegue avisar ninguém?**

**Cenários do mundo real:**

- **Monitoramento de frotas**: Veículo perde sinal 4G → LWT publica `"offline"` → sistema de rastreamento remove o veículo do mapa e dispara alerta para a central.
- **Plantas industriais**: Sensor de temperatura desconecta → LWT aciona alarme → operador investiga antes que a linha de produção pare.
- **Smart Home**: Gateway de casa inteligente cai → LWT atualiza painel → usuário recebe push notification no celular.
- **Saúde/Wearables**: Dispositivo médico perde conexão → LWT aciona protocolo de verificação de paciente.

### Impactos em um sistema IoT em produção

| Sem LWT | Com LWT |
|---|---|
| Sistema assume que dispositivo está online | Estado sempre reflete a realidade |
| Falhas silenciosas passam despercebidas | Detector de falha embutido no protocolo |
| Dashboard exibe dados desatualizados como correntes | Dashboard atualiza status em segundos |
| Necessidade de polling ativo para verificar status | Reativo: broker notifica proativamente |
| Latência de detecção = intervalo do polling | Latência de detecção ≈ timeout do keep-alive |

> **Impacto em produção:** Em sistemas críticos, o LWT pode reduzir o tempo médio de detecção de falhas (MTTD) de minutos para segundos, sem custo adicional de desenvolvimento.

---

## 📌 Retain Flag

### O que é?

A **Retain Flag** é uma flag de 1 bit no cabeçalho de uma mensagem MQTT que instrui o broker a **armazenar** a última mensagem publicada em um tópico. Quando um novo cliente assina esse tópico, ele recebe **imediatamente** a mensagem retida, sem precisar esperar uma nova publicação.

> O broker mantém **uma única mensagem retida por tópico** — sempre a mais recente.

### Como funciona tecnicamente?

```
Publisher → PUBLISH (topic="device/status", payload="online", retain=True)
Broker    → Armazena {"device/status": "online"} no seu cache interno

# Mais tarde, um novo subscriber entra:
Subscriber → SUBSCRIBE("device/status")
Broker     → Envia IMEDIATAMENTE a mensagem retida {"device/status": "online"}
```

Para **limpar** uma mensagem retida, basta publicar com `retain=True` e payload vazio:

```python
client.publish("device/status", payload="", retain=True)
```

### Quando usar Retain Flag?

A Retain Flag é ideal para **mensagens de estado** (não para streams de dados):

| ✅ Use Retain para | ❌ Não use Retain para |
|---|---|
| Status do dispositivo (online/offline) | Leituras periódicas de temperatura |
| Versão do firmware atual | Eventos de log |
| Configuração ativa do equipamento | Dados transacionais sequenciais |
| Posição GPS atual | Streams de áudio/vídeo |
| Último valor conhecido de um atuador | Mensagens com TTL curto |

### Impactos no sistema

**Problema sem Retain:**  
Um dashboard que sobe às 3h da manhã não sabe o estado de nenhum dispositivo até que cada um deles publique uma nova mensagem. Durante esse intervalo, o sistema opera com **estado desconhecido**.

**Com Retain:**  
O dashboard conecta → assina os tópicos → **imediatamente** recebe o último estado de cada dispositivo. Zero polling, zero latência de sincronização.

| Benefício | Detalhe |
|---|---|
| **Sincronização instantânea** | Novo subscriber sempre recebe o estado atual |
| **Eliminação de polling** | Sem necessidade de requisições periódicas de estado |
| **Resiliência a reinicializações** | Estado persiste mesmo que todos desconectem |
| **Bootstrap imediato** | Microserviços sobem já sincronizados com o mundo real |
| **Combinação com LWT** | LWT + retain = rastreamento completo do ciclo de vida |

> **Padrão recomendado:** Use LWT e Retain **juntos** no mesmo tópico de status. Assim, o dispositivo publica `"online"` com retain ao conectar e o broker publica `"offline"` com retain ao detectar queda. O tópico reflete **sempre** o estado atual, para qualquer subscriber, em qualquer momento.

---

## 📂 Estrutura do Projeto

```
Trabalho-MQTT/
├── docker-compose.yml      # Infraestrutura: broker Mosquitto
├── mosquitto.conf          # Configuração do broker
├── sensor_publisher.py     # Script do dispositivo IoT (publisher)
├── monitor_subscriber.py   # Script do dashboard (subscriber)
└── README.md               # Esta documentação
```

---

## 🛠️ Pré-requisitos

- **Docker Desktop** instalado e em execução
- **Python 3.8+** instalado
- **pip** para instalar dependências

Instale a biblioteca Python:

```bash
pip install paho-mqtt
```

---

## 🚀 Passo a Passo de Execução

### Passo 1 — Suba o broker Mosquitto

Abra um terminal na pasta do projeto e execute:

```bash
docker-compose up -d
```

Verifique se o container está rodando:

```bash
docker ps
# Deve aparecer: mqtt-broker    eclipse-mosquitto    Up    0.0.0.0:1883->1883/tcp
```

Para ver os logs do broker em tempo real (opcional, mas útil para entender o que acontece):

```bash
docker logs -f mqtt-broker
```

---

### Passo 2 — Inicie o Monitor (Subscriber)

Abra um **segundo terminal** e execute:

```bash
python monitor_subscriber.py
```

**Saída esperada:**
```
============================================================
  MONITOR SUBSCRIBER — Dashboard de Monitoramento IoT
  Demonstração: Retain Flag (A) e LWT (B)
============================================================

[MONITOR] 💡 Dica: inicie o sensor_publisher.py em outro terminal
[MONITOR] 🔗 Conectando ao broker localhost:1883...
[MONITOR] ✅ [20:30:01] Conectado ao broker com sucesso!
[MONITOR] 👂 Assinado no tópico: 'device/status'
[MONITOR] 👂 Assinado no tópico: 'device/sensor/temperature'
[MONITOR] ⏳ Aguardando mensagens...
```

> **Nota:** Se o publisher já foi executado antes e publicou `"online"` com retain, o monitor receberá essa mensagem **imediatamente** após o subscribe, mesmo sem o publisher estar ativo.

---

### Passo 3 — Inicie o Publisher (Sensor IoT)

Abra um **terceiro terminal** e execute:

```bash
python sensor_publisher.py
```

**Saída esperada no publisher:**
```
============================================================
  SENSOR PUBLISHER — Demonstração LWT + Retain Flag
============================================================
[PUBLISHER] 🪦 LWT configurado: se cair inesperadamente, broker publicará 'offline' em 'device/status'
[PUBLISHER] 🔗 Conectando ao broker localhost:1883...
[PUBLISHER] ✅ Conectado ao broker MQTT com sucesso!
[PUBLISHER] 📌 Mensagem RETIDA publicada: 'device/status' → 'online'
[PUBLISHER] 📡 Iniciando publicação de dados por 15s...
[PUBLISHER] 🌡️  Dado publicado: temperatura=22.3°C
[PUBLISHER] 🌡️  Dado publicado: temperatura=22.6°C
...
============================================================
  ⚡ SIMULANDO QUEDA DE ENERGIA / CRASH DO PROCESSO!
  O broker detectará a desconexão e acionará o LWT.
  Observe o subscriber receber 'offline' automaticamente.
============================================================
```

---

### Passo 4 — Observe o Monitor

Volte ao terminal do subscriber e observe:

**A) Recebimento imediato do Retain Flag (aparece logo após o publisher conectar):**

```
────────────────────────────────────────────────────────────
  📌 RETAIN FLAG DETECTADO — Estado Imediato Recebido
────────────────────────────────────────────────────────────
  Tópico  : device/status
  Payload : 'online'
  Horário : 20:30:15
  Retain  : TRUE ← Esta mensagem foi ARMAZENADA pelo broker

  ✅ PROVA DO RETAIN: O subscriber recebeu 'online' INSTANTANEAMENTE
     ao se conectar, sem precisar aguardar nova publicação do sensor.
────────────────────────────────────────────────────────────
```

**B) Recebimento do LWT quando o publisher "cai" (~15 segundos depois):**

```
────────────────────────────────────────────────────────────
  🚨 ALERTA DE LWT — DISPOSITIVO DETECTADO COMO OFFLINE
────────────────────────────────────────────────────────────
  Tópico  : device/status
  Payload : 'offline'
  Horário : 20:30:32

  ⚠️  PROVA DO LWT: O publisher NÃO enviou um DISCONNECT normal.
     O BROKER detectou a queda e publicou 'offline' AUTOMATICAMENTE.
     → Ação recomendada: enviar alerta, acionar failover, notificar equipe.
────────────────────────────────────────────────────────────
```

> **Tempo de detecção:** O LWT é acionado após o timeout do keep-alive (padrão: 60 segundos). Para ver mais rápido em testes, reduza `keepalive=60` para `keepalive=10` no `sensor_publisher.py`.

---

### Passo 5 — Teste o Retain Flag de forma isolada

Para provar que o Retain funciona independentemente:

1. Execute o publisher e deixe ele conectar (publica `"online"` com retain)
2. **Finalize o publisher** normalmente (Ctrl+C) ou espere o crash
3. **Finalize o monitor** (Ctrl+C)
4. **Reinicie somente o monitor**: `python monitor_subscriber.py`
5. Observe: mesmo sem o publisher ativo, o monitor recebe `"online"` (ou `"offline"`) **imediatamente** — prova que o broker armazena a mensagem retida.

---

### Passo 6 — Encerrar tudo

```bash
docker-compose down
```

---

## 🔬 O que Observar nos Terminais

| Evento | Terminal Publisher | Terminal Monitor |
|---|---|---|
| Publisher conecta | `✅ Conectado` | `📌 RETAIN: 'online' recebido imediatamente` |
| Publisher publica dados | `🌡️ temperatura=XX°C` | `🌡️ Dado recebido: {"temperature": XX}` |
| Publisher "cai" (os._exit) | `⚡ SIMULANDO QUEDA` | *(aguarda keep-alive timeout)* |
| Broker detecta queda | *(processo morto)* | `🚨 ALERTA LWT: 'offline' recebido` |
| Novo subscriber conecta | *(publisher está offline)* | `📌 RETAIN: último estado recebido de imediato` |

---

## 📚 Referências

- [MQTT 5.0 Specification — Will Message](https://docs.oasis-open.org/mqtt/mqtt/v5.0/os/mqtt-v5.0-os.html#_Toc3901235)
- [Eclipse Mosquitto Documentation](https://mosquitto.org/documentation/)
- [Paho-MQTT Python Client](https://eclipse.dev/paho/files/paho.mqtt.python/html/index.html)
- [HiveMQ — MQTT Last Will and Testament](https://www.hivemq.com/blog/mqtt-essentials-part-9-last-will-and-testament/)
- [HiveMQ — MQTT Retained Messages](https://www.hivemq.com/blog/mqtt-essentials-part-8-retained-messages/)
