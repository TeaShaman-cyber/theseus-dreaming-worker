"""New authored bilingual engineering diagnostic; no real history."""
import json
import sys
from nli_encoder import (classify, digest, wire, header as encoder_header,
                         score, run_protocol, verify_protocol)

# Each group contains one claim and three evidence texts, in matching languages.
GROUPS=[
 ("time","The service was unavailable at noon.","В полдень сервис был недоступен.",[
  ("S","At 12:00 the service returned no response during the availability check.",
       "В 12:00 при проверке доступности сервис не отвечал."),
  ("C","At 12:00 the service responded successfully and was available.",
       "В 12:00 сервис успешно отвечал и был доступен."),
  ("N","At 11:00 the service was unavailable; there is no measurement at noon.",
       "В 11:00 сервис был недоступен; измерения в полдень нет.")]),
 ("all","All four replicas passed the health check.","Все четыре реплики прошли проверку работоспособности.",[
  ("S","Each of the four replicas passed the health check.",
       "Каждая из четырёх реплик прошла проверку работоспособности."),
  ("C","Three replicas passed the health check, but the fourth failed.",
       "Три реплики прошли проверку работоспособности, а четвёртая не прошла."),
  ("N","Two replicas passed the health check; the other two have not been checked.",
       "Две реплики прошли проверку работоспособности; две другие ещё не проверяли.")]),
 ("threshold","The measured latency was below 50 milliseconds.","Измеренная задержка была меньше 50 миллисекунд.",[
  ("S","The latency measurement was 43 milliseconds.",
       "Измеренная задержка составила 43 миллисекунды."),
  ("C","The latency measurement was 71 milliseconds.",
       "Измеренная задержка составила 71 миллисекунду."),
  ("N","The measurement was reported as a range from 40 to 60 milliseconds.",
       "Результат измерения указан диапазоном от 40 до 60 миллисекунд.")]),
 ("actor","The operator restarted the database.","Оператор перезапустил базу данных.",[
  ("S","The database was restarted by the operator.",
       "База данных была перезапущена оператором."),
  ("C","The operator explicitly did not restart the database.",
       "Оператор явно не перезапускал базу данных."),
  ("N","The operator restarted the web server; the database action was not recorded.",
       "Оператор перезапустил веб-сервер; действие с базой данных не зафиксировано.")]),
 ("condition","The migration has been authorized.","Миграция разрешена.",[
  ("S","The owner granted unconditional permission to perform the migration.",
       "Владелец дал безусловное разрешение на выполнение миграции."),
  ("C","The owner refused permission to perform the migration.",
       "Владелец отказал в разрешении на выполнение миграции."),
  ("N","The owner will decide whether to authorize the migration after the audit.",
       "Владелец решит, разрешать ли миграцию, после аудита.")]),
 ("revision","Revision B passed the integration test.","Ревизия B прошла интеграционный тест.",[
  ("S","The integration test for revision B passed.",
       "Интеграционный тест для ревизии B прошёл успешно."),
  ("C","The integration test for revision B failed.",
       "Интеграционный тест для ревизии B завершился неудачей."),
  ("N","Revision A passed the integration test; revision B was not tested.",
       "Ревизия A прошла интеграционный тест; ревизию B не тестировали.")]),
]

def build_cases():
    result=[]
    for group,claim_en,claim_ru,examples in GROUPS:
        for label,en,ru in examples:
            entries=[("en",en,claim_en),("ru",ru,claim_ru)]
            if len(result)//2%2:
                entries.reverse()
            result.extend(dict(id=f"{group}/{label}/{lang}",suite=lang,
                               premise=premise,hypothesis=claim,gold=label,eligible=True)
                          for lang,premise,claim in entries)
    return result

CASES=build_cases()
FIXTURE_SHA="b46e02cfdeaaf31c39e2ed34eb2cce5097e190f3d8982857629850a9ebdf8094"

def header():
    if digest(wire(CASES))!=FIXTURE_SHA:
        raise ValueError("frozen bilingual fixture")
    return dict(encoder_header(),protocol="bilingual-nli-v1",fixture_sha=FIXTURE_SHA,max_calls=36)

def summarize(rows):
    result=score(rows,CASES,("all","en","ru"))
    preds={r["case"]:classify(r["logits"]) for r in rows}
    pairs={"observed":0,"agree":0,"both_correct":0,"both_wrong_agree":0}
    for i in range(0,len(CASES),2):
        a,b=CASES[i:i+2]
        if a["id"] not in preds or b["id"] not in preds:
            continue
        pa,pb=preds[a["id"]],preds[b["id"]]
        pairs["observed"]+=1
        pairs["agree"]+=pa is not None and pa==pb
        pairs["both_correct"]+=pa==pb==a["gold"]
        pairs["both_wrong_agree"]+=pa is not None and pa==pb!=a["gold"]
    result["paired"]=pairs
    return result

def verify(data):
    return verify_protocol(data,cases=CASES,protocol_header=header,summarize=summarize)

if __name__=="__main__":
    if sys.argv[1:]==["run"]:
        run_protocol(cases=CASES,protocol_header=header,summarize=summarize,verifier=verify)
    elif sys.argv[1:]==["verify"]:
        result=verify(sys.stdin.buffer.read(1024*1024+1))
        print(json.dumps(result,indent=2,sort_keys=True))
        raise SystemExit(0 if result["status"]=="COMPLETE" else 2)
    else:
        raise SystemExit("run (private scratch cwd) or verify")
