"""Reproducible public synthetic pilot. No campaign labels or external API."""
import json
from .engine6 import Evidence,EvidenceIndex,text_hash
from .engine6_ai import benchmark,rank,context_pack

# Deliberately small disclosed cases: test algorithm mechanics, not generalization.
ROWS=(
    ("development","d1","rota","A viajante percorreu o caminho das montanhas.","A rota da exposição foi mencionada sem destino.","O padeiro abriu a janela."),
    ("development","d2","cura","O tratamento da febre ocupou a curandeira.","A cura foi apenas uma palavra no quadro.","Os pescadores voltaram."),
    ("development","d3","abrigo","O refúgio protegia os peregrinos.","O abrigo constava no título de um livro.","A mercadora pesou o tecido."),
    ("development","d4","comercio","A troca de tecidos sustentava a aldeia.","O comercio aparecia num cartaz antigo.","O sino tocou."),
    ("development","d5","reparo","A manutenção recuperou a comporta.","O reparo foi citado num poema.","A menina sorriu."),
    ("development","d6","estudo","A pesquisa revelou inscrições antigas.","O estudo figurava no índice.","A lenha secava."),
    ("validation","v1","provisoes","Os mantimentos foram guardados para o inverno.","As provisoes apareciam no título de uma canção.","O pintor misturou pigmentos."),
    ("validation","v2","amizade","O companheirismo cresceu durante a travessia.","A amizade foi citada numa placa.","A neblina cobriu o lago."),
    ("validation","v3","batalha","O confronto encerrou a disputa na ponte.","A batalha era o título de uma peça.","A costureira abriu o armário."),
    ("validation","v4","agua","O reservatorio abastecia as casas.","A agua estava no nome de um poema.","O músico afinou o alaúde."),
    ("validation","v5","rota","O percurso atravessava a floresta de pinheiros.","A estrada tinha uma placa com a palavra rota.","A chuva cessou."),
    ("validation","v6","cura","O remedio reduziu a febre do viajante.","A cura era tema de um mural.","As crianças ouviram o sino."),
)

def cases():
    result=[]
    for part,cid,query,*texts in ROWS:
        # Rotate the positive ID position: a tie must not always favor the label.
        shift=(int(cid[1:])-1)%len(texts)
        sources={cid+"_"+str((i+shift)%len(texts)):s for i,s in enumerate(texts)}
        rows=[Evidence(cid+"_"+str(i),key,text_hash(s),0,len(s),s,"draft","episodic",("player",))
              for i,(key,s) in enumerate(sources.items())]
        result.append({"id":cid,"partition":part,"lineage":cid,"query":query,
                       "audience":"player","at":0,"index":EvidenceIndex(rows,sources),"relevant":[cid+"_"+str(shift)]})
    return result

def run(root=None):
    report=benchmark(cases())
    if root is not None:
        from .engine6_context import from_campaign
        ctx=from_campaign(root)
        # Smoke test only. No historical relevance labels; no empirical recall claim.
        rows=rank(ctx.index,"viagem caminho", "director",ctx.at,limit=5)
        packed=context_pack(rows,2000)
        report["campaign_smoke"]={"head_sha256":ctx.head_sha256,
                                  "retrieved":len(rows),"packed":len(packed["records"]),
                                  "used_characters":packed["used_characters"],
                                  "campaign_changed":False,"quality_measured":False}
    return report

if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser();p.add_argument("--root")
    print(json.dumps(run(p.parse_args().root),ensure_ascii=False,sort_keys=True))
