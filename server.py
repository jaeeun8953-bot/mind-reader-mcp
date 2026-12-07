import os, re, math, json
from collections import Counter
from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations

mcp = FastMCP('Mind Reader', host='0.0.0.0', port=int(os.getenv('PORT','8000')), stateless_http=True, json_response=True)

def retrieve(question, records, k=12):
 def grams(text):
  text=re.sub(r'[^가-힣a-z0-9]','',text.lower())
  return Counter(text[i:i+j] for j in (2,3) for i in range(max(0,len(text)-j+1)))
 docs=[grams(r) for r in records]; q=grams(question)
 df=Counter(g for d in docs for g in d)
 def weight(g): return 1+math.log((1+len(docs))/(1+df[g]))
 def norm(d): return math.sqrt(sum((v*weight(g))**2 for g,v in d.items()))
 nq=norm(q)
 scores=[]
 for i,d in enumerate(docs):
  den=nq*norm(d)
  score=sum(v*d.get(g,0)*weight(g)**2 for g,v in q.items())/den if den else 0
  if score>0: scores.append((score,i))
 return [i for _,i in sorted(scores,key=lambda x:(-x[0],x[1]))[:k]]

def parse_array(value: str, name: str) -> list:
    try:
        result = json.loads(value)
    except (ValueError, TypeError) as exc:
        raise ValueError(f'{name}: JSON 배열 문자열이 필요합니다.') from exc
    if not isinstance(result, list):
        raise ValueError(f'{name}: JSON 배열이 필요합니다.')
    return result

# Pure computation on supplied input; no storage, external calls or destructive effects.
@mcp.tool(annotations=ToolAnnotations(title='Search supplied observations', readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False))
def search_memories(question: str, person_id: str, observations_json: str, document_text: str = '') -> dict:
    """Search only the selected person's supplied observations. observations_json is a JSON-encoded array of objects, each requiring person_id, id and fact. No server-side storage."""
    observations = parse_array(observations_json, 'observations_json')
    if any(not isinstance(r, dict) or not all(isinstance(r.get(k), str) for k in ('person_id', 'id', 'fact')) for r in observations):
        raise ValueError('각 기록에 person_id, id, fact 문자열이 필요합니다.')
    records = [r for r in observations if r.get('person_id') == person_id and isinstance(r.get('fact'), str)]
    indices = retrieve(question+' '+document_text[:3000], [r['fact'] for r in records])
    return {'person_id':person_id,'total':len(records),'retrieved_count':len(indices),'observations':[records[i] for i in indices], 'method':'character 2–3 gram TF-IDF cosine, top 12'}

# Pure computation on supplied input; no storage, external calls or destructive effects.
@mcp.tool(annotations=ToolAnnotations(title='Structure observation without storage', readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False))
def structure_observation(person_id: str, observation_id: str, behavior: str, situation: str = '', interpretation: str = '', feeling: str = '', category: str = '') -> dict:
    """Structure an observation for the agent to retain in its own session. Does not persist data."""
    if not behavior.strip(): raise ValueError('관찰한 행동이 필요합니다.')
    return {'person_id':person_id,'id':observation_id,'fact':('상황: '+situation+' / ' if situation else '')+behavior,'interpretation':interpretation,'feeling':feeling,'category':category}

# Pure computation on supplied input; no storage, external calls or destructive effects.
@mcp.tool(annotations=ToolAnnotations(title='Calculate evidence sufficiency', readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False))
def evidence_score(direct_ids_json: str, indirect_ids_json: str, retrieved_ids_json: str) -> dict:
    """Each argument is a JSON-encoded array of string IDs. Validate cited IDs against retrieved records; heuristic, not accuracy."""
    direct_ids, indirect_ids, retrieved_ids = [parse_array(v, n) for v, n in [(direct_ids_json, 'direct_ids_json'), (indirect_ids_json, 'indirect_ids_json'), (retrieved_ids_json, 'retrieved_ids_json')]]
    if any(not isinstance(x, str) for a in (direct_ids, indirect_ids, retrieved_ids) for x in a):
        raise ValueError('기록 ID는 문자열이어야 합니다.')
    valid=set(retrieved_ids); direct=set(direct_ids)&valid; indirect=(set(indirect_ids)&valid)-direct
    return {'direct_ids':sorted(direct),'indirect_ids':sorted(indirect),'score':min(100,20*len(direct)+min(15,5*len(indirect))),'note':'근거 충분도 임시 지표이며 정확도가 아닙니다.'}

# Pure computation on supplied input; no storage, external calls or destructive effects.
@mcp.tool(annotations=ToolAnnotations(title='Summarize verification scores', readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False))
def summarize_verification(scores_json: str) -> dict:
    """scores_json is a JSON-encoded array of user-confirmed numeric scores (1, 0.5, 0)."""
    scores = parse_array(scores_json, 'scores_json')
    if any(type(s) not in (int, float) or s not in (0,0.5,1) for s in scores): raise ValueError('판정은 0, 0.5, 1만 가능합니다.')
    n=len(scores)
    return {'count':n,'full_match_percent':100*scores.count(1)/n if n else None,'weighted_percent':100*sum(scores)/n if n else None}

if __name__ == '__main__':
    mcp.run(transport='streamable-http')
