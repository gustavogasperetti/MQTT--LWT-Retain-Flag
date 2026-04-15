"""
monitor_subscriber.py
======================
Simula um dashboard ou back-end de monitoramento que observa o estado
de dispositivos IoT conectados via MQTT.

Demonstra o recebimento de:
  A) Mensagem RETIDA (Retain Flag): ao se conectar ao broker, o subscriber
     recebe IMEDIATAMENTE o último estado publicado com retain=True,
     sem precisar esperar a próxima publicação do dispositivo.

  B) Mensagem de LWT: quando o publisher cai de forma inesperada,
     o broker automaticamente publica a mensagem Last Will and Testament
     ('offline'), que este subscriber recebe e exibe como alerta.

Dependências:
  pip install paho-mqtt
"""

import paho.mqtt.client as mqtt
import datetime

# ─────────────────────────────────────────────
# Configurações do broker e assinaturas
# ─────────────────────────────────────────────
BROKER_HOST  = "localhost"
BROKER_PORT  = 1883
CLIENT_ID    = "monitor-dashboard-001"

# Tópico de status do dispositivo (onde chegam LWT e mensagens retidas)
STATUS_TOPIC = "device/status"

# Tópico de dados do sensor (monitoramento de dados periódicos)
DATA_TOPIC   = "device/sensor/temperature"


# ─────────────────────────────────────────────
# Helpers de formatação
# ─────────────────────────────────────────────
def timestamp() -> str:
    """Retorna o timestamp atual formatado para os logs."""
    return datetime.datetime.now().strftime("%H:%M:%S")


def print_banner(title: str, char: str = "─", width: int = 60):
    """Imprime um banner decorado no console."""
    print(f"\n{'─' * width}")
    print(f"  {title}")
    print(f"{'─' * width}")


# ─────────────────────────────────────────────
# Callbacks do cliente MQTT
# ─────────────────────────────────────────────
def on_connect(client, userdata, flags, rc, properties=None):
    """
    Chamado quando a conexão com o broker é estabelecida.
    É aqui que realizamos as assinaturas (subscribe).
    """
    if rc == 0:
        print(f"\n[MONITOR] ✅ [{timestamp()}] Conectado ao broker com sucesso!")

        # Assina o tópico de status do dispositivo
        client.subscribe(STATUS_TOPIC, qos=1)
        print(f"[MONITOR] 👂 Assinado no tópico: '{STATUS_TOPIC}'")

        # Assina o tópico de dados do sensor
        client.subscribe(DATA_TOPIC, qos=0)
        print(f"[MONITOR] 👂 Assinado no tópico: '{DATA_TOPIC}'")

        print("\n[MONITOR] ⏳ Aguardando mensagens...")
        print("[MONITOR]    (Se o publisher já estiver ativo, a mensagem")
        print("[MONITOR]     retida 'online' chegará em instantes...)\n")
    else:
        print(f"[MONITOR] ❌ Falha na conexão. Código de retorno: {rc}")


def on_message(client, userdata, message):
    """
    Chamado toda vez que uma mensagem é recebida em algum dos tópicos assinados.
    Aqui demonstramos claramente a diferença entre mensagem retida e LWT.
    """
    topic   = message.topic
    payload = message.payload.decode("utf-8")
    ts      = timestamp()

    # ─────────────────────────────────────────────────────────────────
    # Tópico de STATUS: aqui chegam tanto o Retain Flag quanto o LWT
    # ─────────────────────────────────────────────────────────────────
    if topic == STATUS_TOPIC:

        # ┌──────────────────────────────────────────────────────────────┐
        # │            (A) RETAIN FLAG — Prova de funcionamento          │
        # │                                                              │
        # │ message.retain == True indica que esta mensagem foi          │
        # │ armazenada pelo broker e enviada IMEDIATAMENTE após o        │
        # │ subscribe(). Não foi necessário aguardar nova publicação.    │
        # │                                                              │
        # │ Isso resolve o problema de "estado desconhecido": um novo    │
        # │ monitor sempre saberá o último estado do dispositivo.        │
        # └──────────────────────────────────────────────────────────────┘
        if message.retain:
            print_banner("📌 RETAIN FLAG DETECTADO — Estado Imediato Recebido")
            print(f"  Tópico  : {topic}")
            print(f"  Payload : '{payload}'")
            print(f"  Horário : {ts}")
            print(f"  Retain  : TRUE ← Esta mensagem foi ARMAZENADA pelo broker")
            print(f"\n  ✅ PROVA DO RETAIN: O subscriber recebeu '{payload}' INSTANTANEAMENTE")
            print(f"     ao se conectar, sem precisar aguardar nova publicação do sensor.")
            print(f"{'─' * 60}\n")

        # ┌──────────────────────────────────────────────────────────────┐
        # │       (B) LAST WILL AND TESTAMENT — Prova de funcionamento   │
        # │                                                              │
        # │ Quando o publisher cai (os._exit), o broker detecta o        │
        # │ timeout do keep-alive e publica automaticamente a mensagem   │
        # │ LWT configurada em will_set().                               │
        # │                                                              │
        # │ message.retain ainda é True porque o LWT foi configurado     │
        # │ com retain=True, garantindo que futuros subscribers também   │
        # │ saibam que o dispositivo está OFFLINE.                        │
        # └──────────────────────────────────────────────────────────────┘
        elif payload == "offline":
            print_banner("🚨 ALERTA DE LWT — DISPOSITIVO DETECTADO COMO OFFLINE")
            print(f"  Tópico  : {topic}")
            print(f"  Payload : '{payload}'")
            print(f"  Horário : {ts}")
            print(f"  Retain  : {message.retain}")
            print(f"\n  ⚠️  PROVA DO LWT: O publisher NÃO enviou um DISCONNECT normal.")
            print(f"     O BROKER detectou a queda e publicou 'offline' AUTOMATICAMENTE.")
            print(f"     → Ação recomendada: enviar alerta, acionar failover, notificar equipe.")
            print(f"{'─' * 60}\n")

        # Mensagem de status sem retain (ex: "online" publicado normalmente)
        else:
            print(f"[MONITOR] 📶 [{ts}] Status atualizado: '{topic}' → '{payload}'")

    # ─────────────────────────────────────────────────────────────────
    # Tópico de DADOS DO SENSOR
    # ─────────────────────────────────────────────────────────────────
    elif topic == DATA_TOPIC:
        print(f"[MONITOR] 🌡️  [{ts}] Dado recebido: {payload}")


def on_disconnect(client, userdata, rc, properties=None):
    """Chamado quando o cliente se desconecta."""
    if rc != 0:
        print(f"\n[MONITOR] ⚠️  Desconexão inesperada (rc={rc}).")
    else:
        print("\n[MONITOR] 🔌 Desconectado do broker.")


# ─────────────────────────────────────────────
# Configuração do cliente e ponto de entrada
# ─────────────────────────────────────────────
def main():
    print("=" * 60)
    print("  MONITOR SUBSCRIBER — Dashboard de Monitoramento IoT")
    print("  Demonstração: Retain Flag (A) e LWT (B)")
    print("=" * 60)
    print("\n[MONITOR] 💡 Dica: inicie o sensor_publisher.py em outro terminal")
    print("[MONITOR]    e observe as mensagens chegando aqui.\n")

    client = mqtt.Client(
        client_id            = CLIENT_ID,
        protocol             = mqtt.MQTTv5,
        callback_api_version = mqtt.CallbackAPIVersion.VERSION2
    )

    # Registra os callbacks
    client.on_connect    = on_connect
    client.on_message    = on_message
    client.on_disconnect = on_disconnect

    # Conecta ao broker
    print(f"[MONITOR] 🔗 Conectando ao broker {BROKER_HOST}:{BROKER_PORT}...")
    client.connect(BROKER_HOST, BROKER_PORT, keepalive=60)

    # loop_forever() bloqueia e mantém o subscriber ativo indefinidamente.
    # Use Ctrl+C para encerrar.
    try:
        client.loop_forever()
    except KeyboardInterrupt:
        print("\n[MONITOR] 🛑 Encerrando monitor por solicitação do usuário.")
        client.disconnect()


if __name__ == "__main__":
    main()
