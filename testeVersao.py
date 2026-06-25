import time
import threading
from datetime import datetime
from flask import Flask, request
from obsws_python import ReqClient

# ---------------- OBS ----------------

client = ReqClient(
    host="localhost",
    port=4455,
    password="RML_OBS2026"
)

SCENE_CRONOMETRO = "CRONOMETRO"
SCENE_F4 = "F4 - LOTES SEM PIP"

# IDs DAS FONTES
ID_INICIAL = 7
ID_REPASSE = 1
ID_ENCERRAMENTO = 11

# TEMPOS
TEMPO_INICIAL = 20 * 60
TEMPO_REPASSE = 2 * 60
TEMPO_ENCERRAMENTO = 2 * 60

# ---------------- FLASK ----------------

app = Flask(__name__)

cronometro_rodando = False

# ---------------- CALCULO AUTOMATICO ----------------

def calcular_tempo_restante(horario_str):
    agora = datetime.now()

    hora, minuto = map(int, horario_str.split(":"))

    inicio = agora.replace(
        hour=hora,
        minute=minuto,
        second=0,
        microsecond=0
    )

    segundos_passados = int(
        (agora - inicio).total_seconds()
    )

    restante = TEMPO_INICIAL - segundos_passados

    if restante < 0:
        restante = 0

    return restante

# ---------------- CENAS ----------------

def trocar_cena(nome):
    try:
        client.set_current_program_scene(nome)
        print(f"Cena alterada para: {nome}")
    except Exception as e:
        print("Erro ao trocar cena:", e)

# ---------------- FONTES ----------------

def desligar_todas():
    try:
        client.set_scene_item_enabled(
            scene_name=SCENE_CRONOMETRO,
            item_id=ID_INICIAL,
            enabled=False
        )

        client.set_scene_item_enabled(
            scene_name=SCENE_CRONOMETRO,
            item_id=ID_REPASSE,
            enabled=False
        )

        client.set_scene_item_enabled(
            scene_name=SCENE_CRONOMETRO,
            item_id=ID_ENCERRAMENTO,
            enabled=False
        )

    except Exception as e:
        print("Erro:", e)

def mostrar_fonte(item_id):
    desligar_todas()

    client.set_scene_item_enabled(
        scene_name=SCENE_CRONOMETRO,
        item_id=item_id,
        enabled=True
    )

# ---------------- CRONOMETRO ----------------

def executar_cronometro(item_id, tempo):
    global cronometro_rodando

    if cronometro_rodando:
        print("⚠️ Já existe um cronômetro rodando")
        return

    cronometro_rodando = True

    try:
        print(f"🚀 Iniciando cronômetro ID {item_id}")

        mostrar_fonte(item_id)

        time.sleep(0.3)

        trocar_cena(SCENE_CRONOMETRO)

        if tempo <= 0:
            print("Tempo já expirado")
            trocar_cena(SCENE_F4)
            return

        for i in range(tempo, 0, -1):
            minutos = i // 60
            segundos = i % 60

            print(f"{minutos:02d}:{segundos:02d}")

            time.sleep(1)

        print("🏁 Tempo encerrado")

        trocar_cena(SCENE_F4)

    except Exception as e:
        print("ERRO:", e)

    finally:
        cronometro_rodando = False

# ---------------- HTML ----------------

@app.route("/")
def home():
    return """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Cronômetro OBS</title>

        <style>
            body{
                font-family: Arial;
                text-align:center;
                margin-top:50px;
                background:#111;
                color:white;
            }

            input{
                font-size:24px;
                padding:10px;
                margin:20px;
            }

            button{
                width:250px;
                height:80px;
                font-size:24px;
                margin:10px;
                cursor:pointer;
            }
        </style>
    </head>
    <body>

        <h1>CONTROLE CRONÔMETRO OBS</h1>

        <h2>Horário Previsto do Lote</h2>

        <input
            type="time"
            id="horario"
            value="14:40"
        >

        <br>

        <button onclick="iniciarInicial()">
            INICIAL
        </button>

        <button onclick="fetch('/repasse',{method:'POST'})">
            REPASSE (2 MIN)
        </button>

        <button onclick="fetch('/encerramento',{method:'POST'})">
            ENCERRAMENTO (2 MIN)
        </button>

        <script>

        function iniciarInicial(){

            const horario =
                document.getElementById('horario').value;

            fetch('/inicial',{
                method:'POST',
                headers:{
                    'Content-Type':'application/json'
                },
                body:JSON.stringify({
                    horario:horario
                })
            });

        }

        </script>

    </body>
    </html>
    """

# ---------------- ROTAS ----------------

@app.route("/inicial", methods=["POST"])
def inicial():

    dados = request.get_json()

    horario = dados["horario"]

    tempo_restante = calcular_tempo_restante(horario)

    print(f"Horário previsto: {horario}")
    print(f"Tempo restante: {tempo_restante}s")

    threading.Thread(
        target=executar_cronometro,
        args=(ID_INICIAL, tempo_restante),
        daemon=True
    ).start()

    return "OK"

@app.route("/repasse", methods=["POST"])
def repasse():

    threading.Thread(
        target=executar_cronometro,
        args=(ID_REPASSE, TEMPO_REPASSE),
        daemon=True
    ).start()

    return "OK"

@app.route("/encerramento", methods=["POST"])
def encerramento():

    threading.Thread(
        target=executar_cronometro,
        args=(ID_ENCERRAMENTO, TEMPO_ENCERRAMENTO),
        daemon=True
    ).start()

    return "OK"

# ---------------- START ----------------

if __name__ == "__main__":
    print("Servidor iniciado")

    app.run(
        host="0.0.0.0",
        port=5000,
        debug=False
    )