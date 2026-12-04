import os, re, math, json
from collections import Counter
from mcp.server.fastmcp import FastMCP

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

@mcp.tool()
def search_memories(question: str, person_id: str, observations: list[dict], document_text: str = '') -> dict:
    """Search only the selected person's supplied observations. Each record requires person_id, id and fact. No server-side storage."""
    records = [r for r in observations if r.get('person_id') == person_id and isinstance(r.get('fact'), str)]
    indices = retrieve(question+' '+document_text[:3000], [r['fact'] for r in records])
    return {'person_id':person_id,'total':len(records),'retrieved_count':len(indices),'observations':[records[i] for i in indices], 'method':'character 2–3 gram TF-IDF cosine, top 12'}

@mcp.tool()
def structure_observation(person_id: str, observation_id: str, behavior: str, situation: str = '', interpretation: str = '', feeling: str = '', category: str = '') -> dict:
    """Structure an observation for the agent to retain in its own session. Does not persist data."""
    if not behavior.strip(): raise ValueError('관찰한 행동이 필요합니다.')
    return {'person_id':person_id,'id':observation_id,'fact':('상황: '+situation+' / ' if situation else '')+behavior,'interpretation':interpretation,'feeling':feeling,'category':category}

@mcp.tool()
def evidence_score(direct_ids: list[str], indirect_ids: list[str], retrieved_ids: list[str]) -> dict:
    """Validate cited IDs against retrieved records and compute the original heuristic, not accuracy."""
    valid=set(retrieved_ids); direct=set(direct_ids)&valid; indirect=(set(indirect_ids)&valid)-direct
    return {'direct_ids':sorted(direct),'indirect_ids':sorted(indirect),'score':min(100,20*len(direct)+min(15,5*len(indirect))),'note':'근거 충분도 임시 지표이며 정확도가 아닙니다.'}

@mcp.tool()
def summarize_verification(scores: list[float]) -> dict:
    """Calculate metrics from user-confirmed scores (1, 0.5, 0)."""
    if any(s not in (0,0.5,1) for s in scores): raise ValueError('판정은 0, 0.5, 1만 가능합니다.')
    n=len(scores)
    return {'count':n,'full_match_percent':100*scores.count(1)/n if n else None,'weighted_percent':100*sum(scores)/n if n else None}

if __name__ == '__main__':
    mcp.run(transport='streamable-http')
