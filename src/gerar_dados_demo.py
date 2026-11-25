"""Gera dados FICTÍCIOS no mesmo formato da coleta real, só para testar o pipeline
(tratamento -> HDFS -> Hive -> dashboard) antes de ter a chave da API.

ATENÇÃO: estes dados NÃO podem ser usados no relatório nem apresentados à clínica.
Todo título recebe o prefixo "[DEMO]" e o dashboard mostra um aviso em vermelho.

Uso:  python src/gerar_dados_demo.py
"""
import hashlib
import json
import random
from datetime import datetime, timedelta, timezone

import config

random.seed(42)

FRASES = [
    "esse vídeo me ajudou muito a entender minha {t}",
    "faço terapia há dois meses e já sinto diferença",
    "preciso de ajuda mas não tenho coragem de procurar um psicólogo",
    "alguém sabe se o SUS oferece acompanhamento psicológico",
    "me identifiquei com cada palavra, sofro com {t} desde a adolescência",
    "minha psicóloga falou exatamente isso na última sessão",
    "queria muito fazer terapia online mas é caro",
    "obrigado por falar de {t} de forma tão clara",
    "comecei o tratamento com psiquiatra e estou melhorando",
    "isso deveria ser ensinado nas escolas",
    "a crise vem sempre à noite e não consigo dormir",
    "meu marido não entende o que é {t}",
    "trabalho demais e estou esgotada",
    "como saber se é {t} ou só cansaço",
]
POPULARIDADE = {  # peso relativo de views por termo (só para a demo ter variação)
    "ansiedade": 3.0, "crise de pânico": 1.6, "depressão": 2.4, "burnout trabalho": 1.8,
    "TDAH adulto": 2.6, "autismo adulto": 2.2, "autoestima": 1.4, "dependência emocional": 1.9,
    "relacionamento abusivo": 1.5, "luto como lidar": 0.8, "terapia psicológica": 1.2,
    "saúde mental": 1.0, "psicologia infantil": 0.9, "insônia": 1.1,
}


def main() -> None:
    config.DIR_RAW.mkdir(parents=True, exist_ok=True)
    agora = datetime.now(timezone.utc)
    canais = [(f"UCdemo{i:03d}", f"Canal Demo {i}") for i in range(60)]
    n_video = 0
    with open(config.DIR_RAW / "videos.jsonl", "w", encoding="utf-8") as fv, \
         open(config.DIR_RAW / "comentarios.jsonl", "w", encoding="utf-8") as fc:
        for termo, peso in POPULARIDADE.items():
            emergente = termo in ("TDAH adulto", "autismo adulto", "burnout trabalho")
            for _ in range(random.randint(40, 70)):
                n_video += 1
                vid = f"demo{n_video:05d}"
                # temas "emergentes" concentram publicações nos meses recentes
                dias = int(random.triangular(0, 365, 30 if emergente else 200))
                pub = agora - timedelta(days=dias, hours=random.randint(0, 23))
                dur = random.choice([45, 58, 240, 480, 720, 900, 1500, 2400, 3600])
                views = int(random.lognormvariate(9, 1.3) * peso)
                likes = int(views * random.uniform(0.02, 0.08))
                ncom = int(views * random.uniform(0.002, 0.01))
                canal = random.choice(canais)
                fv.write(json.dumps({
                    "id": vid, "termo_busca": termo,
                    "snippet": {"title": f"[DEMO] {termo.title()}: o que fazer #{n_video}",
                                "channelId": canal[0], "channelTitle": canal[1],
                                "publishedAt": pub.strftime("%Y-%m-%dT%H:%M:%SZ"),
                                "description": f"Vídeo fictício sobre {termo}.", "tags": [termo, "psicologia"]},
                    "statistics": {"viewCount": str(views), "likeCount": str(likes), "commentCount": str(ncom)},
                    "contentDetails": {"duration": f"PT{dur // 60}M{dur % 60}S"},
                }, ensure_ascii=False) + "\n")
                for k in range(min(ncom, 25)):
                    autor = hashlib.sha256(f"demo{random.randint(0, 3000)}".encode()).hexdigest()[:16]
                    fc.write(json.dumps({
                        "id": f"{vid}c{k}", "video_id": vid, "autor_hash": autor,
                        "texto": random.choice(FRASES).format(t=termo), "likes": random.randint(0, 40),
                        "publicado_em": (pub + timedelta(days=random.randint(0, 20))).strftime("%Y-%m-%dT%H:%M:%SZ"),
                    }, ensure_ascii=False) + "\n")
    print(f"Dados DEMO gerados: {n_video} vídeos em data/raw/ (não use no relatório).")


if __name__ == "__main__":
    main()
