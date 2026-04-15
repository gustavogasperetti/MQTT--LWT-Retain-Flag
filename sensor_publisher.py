"""
sensor_publisher.py
===================
Simula um dispositivo IoT (ex: sensor de temperatura) conectado via MQTT.

Demonstra duas funcionalidades essenciais do protocolo MQTT:
  1. Last Will and Testament (LWT): mensagem enviada AUTOMATICAMENTE pelo broker
     quando este detecta que o cliente se desconectou de forma inesperada.
  2. Retain Flag: garante que qualquer novo assinante receba IMEDIATAMENTE
     a última mensagem publicada em um tópico, sem precisar esperar.

Dependências:
  pip install paho-mqtt
"""

import paho.mqtt.client as mqtt
import time
import os

# ─────────────────────────────────────────────
# Configurações do broker e do dispositivo
# ─────────────────────────────────────────────
BROKER_HOST   = "localhost"
BROKER_PORT   = 1883
CLIENT_ID     = "sensor-device-001"

# Tópico de status do dispositivo
STATUS_TOPIC  = "device/status"

# Tópico de dados do sensor (publicação periódica)
DATA_TOPIC    = "device/sensor/temperature"

# Intervalo entre publicações de dados (segundos)
PUBLISH_INTERVAL = 3

# Tempo de vida do sensor antes de simular a queda (segundos)
UPTIME_BEFORE_CRASH = 15


# ─────────────────────────────────────────────
# Callbacks do cliente MQTT
# ─────────────────────────────────────────────
def on_connect(client, userdata, flags, rc, properties=None):
    """Chamado quando a conexão com o broker é estabelecida."""
    if rc == 0:
        print("[PUBLISHER] ✅ Conectado ao broker MQTT com sucesso!")

        # ┌─────────────────────────────────────────────────────────────┐
        # │                    RETAIN FLAG em ação                      │
        # │                                                             │
        # │ Publicamos "online" com retain=True no tópico de status.    │
        # │ Isso garante que qualquer subscriber que se conectar        │
        # │ DEPOIS desta publicação receba IMEDIATAMENTE este estado,   │
        # │ sem precisar esperar a próxima mensagem periódica.          │
        # │                                                             │
        # │ O broker armazena a última mensagem retida por tópico.      │
        # └─────────────────────────────────────────────────────────────┘
        client.publish(
            topic   = STATUS_TOPIC,
            payload = "online",
            qos     = 1,
            retain  = True   # ← RETAIN FLAG ATIVADA AQUI
        )
        print(f"[PUBLISHER] 📌 Mensagem RETIDA publicada: '{STATUS_TOPIC}' → 'online'")
        print("[PUBLISHER]    (Qualquer novo subscriber receberá 'online' imediatamente ao se conectar)")

    else:
        print(f"[PUBLISHER] ❌ Falha na conexão. Código de retorno: {rc}")


def on_disconnect(client, userdata, rc, properties=None):
    """Chamado quando o cliente se desconecta do broker."""
    if rc != 0:
        print(f"[PUBLISHER] ⚠️  Desconexão inesperada (rc={rc}). O broker irá acionar o LWT.")
    else:
        print("[PUBLISHER] 🔌 Desconexão limpa do broker.")


def on_publish(client, userdata, mid, properties=None, reason_code=None):
    """Chamado quando uma mensagem é confirmada como publicada."""
    pass  # Silencioso para não poluir o terminal


# ─────────────────────────────────────────────
# Configuração do cliente e do LWT
# ─────────────────────────────────────────────
def create_client() -> mqtt.Client:
    """
    Cria e configura o cliente MQTT, incluindo o Last Will and Testament.
    O LWT DEVE ser configurado ANTES do método connect() ser chamado.
    """
    client = mqtt.Client(
        client_id          = CLIENT_ID,
        protocol           = mqtt.MQTTv5,
        callback_api_version = mqtt.CallbackAPIVersion.VERSION2
    )

    # ┌──────────────────────────────────────────────────────────────────┐
    # │              LAST WILL AND TESTAMENT (LWT) — Configuração        │
    # │                                                                  │
    # │ will_set() instrui o BROKER a guardar esta mensagem.             │
    # │ O broker a enviará automaticamente para todos os subscribers     │
    # │ do tópico 'device/status' SE detectar que este cliente se        │
    # │ desconectou de forma INESPERADA (sem enviar o pacote DISCONNECT).│
    # │                                                                  │
    # │ Cenários que disparam o LWT:                                     │
    # │   • Queda de energia no dispositivo                              │
    # │   • Perda de conectividade de rede (Wi-Fi/3G)                    │
    # │   • Travamento ou crash do processo                               │
    # │   • Timeout do keep-alive (sem heartbeat)                        │
    # │                                                                  │
    # │ retain=True → mesmo o LWT fica retido, garantindo que           │
    # │ subscribers futuros saibam que o dispositivo está OFFLINE.        │
    # └──────────────────────────────────────────────────────────────────┘
    client.will_set(
        topic   = STATUS_TOPIC,
        payload = "offline",   # ← PAYLOAD DO LWT
        qos     = 1,
        retain  = True         # ← LWT também retido: estado persiste
    )
    print(f"[PUBLISHER] 🪦 LWT configurado: se cair inesperadamente, broker publicará 'offline' em '{STATUS_TOPIC}'")

    # Registra os callbacks
    client.on_connect    = on_connect
    client.on_disconnect = on_disconnect
    client.on_publish    = on_publish

    return client


# ─────────────────────────────────────────────
# Ponto de entrada principal
# ─────────────────────────────────────────────
def main():
    print("=" * 60)
    print("  SENSOR PUBLISHER — Demonstração LWT + Retain Flag")
    print("=" * 60)

    client = create_client()

    # Conecta ao broker (o LWT já foi registrado no will_set acima)
    print(f"\n[PUBLISHER] 🔗 Conectando ao broker {BROKER_HOST}:{BROKER_PORT}...")
    client.connect(BROKER_HOST, BROKER_PORT, keepalive=60)

    # Inicia o loop de rede em thread separada (não-bloqueante)
    client.loop_start()

    # Aguarda a conexão ser estabelecida
    time.sleep(1)

    # ─────────────────────────────────────────────
    # Loop de publicação de dados do sensor
    # ─────────────────────────────────────────────
    print(f"\n[PUBLISHER] 📡 Iniciando publicação de dados por {UPTIME_BEFORE_CRASH}s...")
    elapsed = 0
    reading = 22.5  # Temperatura inicial simulada

    while elapsed < UPTIME_BEFORE_CRASH:
        reading = round(reading + (0.1 * (elapsed % 3 - 1)), 2)  # Simula variação

        client.publish(
            topic   = DATA_TOPIC,
            payload = f'{{"temperature": {reading}, "unit": "C"}}',
            qos     = 0,
            retain  = False  # Dados periódicos NÃO são retidos (apenas o estado importa)
        )
        print(f"[PUBLISHER] 🌡️  Dado publicado: temperatura={reading}°C")

        time.sleep(PUBLISH_INTERVAL)
        elapsed += PUBLISH_INTERVAL

    # ─────────────────────────────────────────────
    # Simulação de falha abrupta — ACIONA O LWT
    # ─────────────────────────────────────────────
    print("\n" + "=" * 60)
    print("  ⚡ SIMULANDO QUEDA DE ENERGIA / CRASH DO PROCESSO!")
    print("  O broker detectará a desconexão e acionará o LWT.")
    print("  Observe o subscriber receber 'offline' automaticamente.")
    print("=" * 60)

    # os._exit() encerra o processo SEM enviar o pacote MQTT DISCONNECT.
    # Isso faz o broker acreditar que o cliente caiu inesperadamente,
    # disparando assim o LWT após o timeout do keep-alive.
    #
    # ┌────────────────────────────────────────────────────────────────┐
    # │                  LWT SENDO ACIONADO AQUI                      │
    # │                                                                │
    # │ A ausência do pacote DISCONNECT + timeout do keep-alive        │
    # │ faz o broker publicar a mensagem LWT configurada em will_set() │
    # └────────────────────────────────────────────────────────────────┘
    os._exit(1)  # Encerramento forçado — NÃO envia DISCONNECT ao broker


if __name__ == "__main__":
    main()
