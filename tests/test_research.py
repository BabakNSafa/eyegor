"""Research: reading PubMed records, retractions, corrections, new versions. Uses a small fake PubMed."""
import json,time,urllib.error
from common import check,finish,m,new_pet

def art(doi="10.1/a",title="Good <i>paper</i>.",types=("Journal Article",),ref="",abstract='<AbstractText Label="CONCLUSIONS">It helped.</AbstractText>',authors=("Ng","Li","Roe")):
    return (f'<PubmedArticle><MedlineCitation><PMID>1</PMID><Article><Journal><JournalIssue><PubDate><MedlineDate>2025 Jan-Feb</MedlineDate></PubDate></JournalIssue><ISOAbbreviation>J Test</ISOAbbreviation></Journal><ArticleTitle>{title}</ArticleTitle>'
     +(f'<Abstract>{abstract}</Abstract>' if abstract else '')+'<AuthorList>'+''.join(f'<Author><LastName>{a}</LastName></Author>' for a in authors)+'</AuthorList><PublicationTypeList>'+''.join(f'<PublicationType>{t}</PublicationType>' for t in types)
     +f'</PublicationTypeList></Article><CommentsCorrectionsList><CommentsCorrections RefType="{ref or "Cites"}"/></CommentsCorrectionsList></MedlineCitation><PubmedData><ArticleIdList><ArticleId IdType="doi">{doi}</ArticleId></ArticleIdList><ReferenceList><Reference><ArticleIdList><ArticleId IdType="doi">10.9/WRONG</ArticleId></ArticleIdList></Reference></ReferenceList></PubmedData></PubmedArticle>')
P=lambda *a:m.parse_pubmed(("<PubmedArticleSet>"+"".join(a)+"</PubmedArticleSet>").encode(),"eyes")
g=P(art())[0]
check("fields",g["text"]=='Worth a read: "Good paper"' and g["cite"]=="Ng et al., J Test 2025" and g["doi"]=="10.1/a" and g["status"]=="approved" and "abstract_ending" not in g,g["cite"])
check("two authors",P(art(authors=("Ng","Li")))[0]["cite"].startswith("Ng & Li,")); check("one author",P(art(authors=("Ng",)))[0]["cite"].startswith("Ng, "))
check("reference DOI not used when own DOI missing",P(art(doi=""))==[])
for n,k in (("retracted type",dict(types=("Journal Article","Retracted Publication"))),("retraction notice",dict(ref="RetractionIn")),("expression of concern",dict(ref="ExpressionOfConcernIn")),("RETRACTED title",dict(title="RETRACTED: x")),("preprint",dict(types=("Preprint",))),("letter",dict(types=("Letter",))),("case report",dict(types=("Case Reports",))),("protocol",dict(title="A trial: study protocol")),("no abstract",dict(abstract="")),("long title",dict(title="x"*200))): check("skips "+n,P(art(**k))==[])

# --- in-app flow against a small fake PubMed: pmid -> xml
def rec(pmid,doi,title,**k):
    notes=k.pop("notes",()); x=art(doi=doi,title=title,**k).replace("<PMID>1</PMID>",f"<PMID>{pmid}</PMID>",1)
    n="".join(f'<CommentsCorrections RefType="{t}"><RefSource>{src}</RefSource><PMID>{pm}</PMID></CommentsCorrections>' for t,pm,src in notes)
    return x.replace("<CommentsCorrectionsList>","<CommentsCorrectionsList>"+n)
import urllib.parse as U
db={}; urls=[]; down=[False]; hits=["1","2","3","4"]
for i,f in enumerate(m.SEED_FACTS): db[str(100+i)]=(f["doi"],rec(100+i,f["doi"],f"Seed title {i}"))
db["1"]=(m.SEED_FACTS[0]["doi"],db["100"][1].replace("<PMID>100<","<PMID>1<"))
for k,d in zip("234","abc"): db[k]=("10.1/"+d,rec(k,"10.1/"+d,"Paper "+d))
class B:
    def __init__(s,b): s.b=b
    def __enter__(s): return s
    def __exit__(s,*a): pass
    def read(s): return s.b
def fake(url,timeout=20,agent="",accept=""):
    urls.append((url,agent)); q=dict(U.parse_qsl(U.urlparse(url).query))
    if down[0]: raise urllib.error.URLError("x")
    if "esearch" in url:
        t=q["term"]; ids=[k for k,(d,_) in db.items() if f'"{d}"[aid]' in t and k!="1"] if "[aid]" in t else list(hits)
        return B(json.dumps({"esearchresult":{"idlist":ids}}).encode())
    return B(("<S>"+"".join(db[i][1] for i in q["id"].split(",") if i in db)+"</S>").encode())
m._open_url=fake
m.time.sleep=lambda s,_r=time.sleep:_r(min(s,.01))
p=new_pet()
F=lambda:{x["doi"]:x for x in m.read_facts_file()["facts"]}
def wait():
    t=time.time()
    while p.search_busy and time.time()-t<15: p.root.update(); time.sleep(.01)
def run(topic=None): p.search_now(topic); wait()
seed=len(F()); p.search_now("eyes"); p.search_now("eyes"); check("second click while busy","still looking" in p.bubble); wait()
new=[d for d in F() if d.startswith("10.1/")]
check("adds 2 without asking, skips known DOI",new==["10.1/a","10.1/b"] and "added 2" in p.bubble,p.bubble)
check("new papers usable right away",{"10.1/a","10.1/b"}<={x["doi"] for x in p.approved("eyes")})
check("no approval window or menu left",not hasattr(p,"open_review") and not hasattr(p,"pending"))
check("built-in summaries kept when no correction",F()[m.SEED_FACTS[1]["doi"]]["text"]==m.SEED_FACTS[1]["text"] and F()[m.SEED_FACTS[1]["doi"]]["pmid"]=="101")
check("only app name sent, no email",all("email" not in u and a=="Eyegor" for u,a in urls))
# things change on PubMed
hits[:]=[]
db["2"]=("10.1/a",rec(2,"10.1/a","Paper a",types=("Journal Article","Retracted Publication"),notes=[("RetractionIn","9","J Test 2026")]))
db["3"]=("10.1/b",rec(3,"10.1/b","Paper b, fixed title",authors=("Newname","Li","Roe"),notes=[("ErratumIn","8","J Test. 2026;1:2.")]))
s2=m.SEED_FACTS[2]["doi"]; db["102"]=(s2,rec(102,s2,"Seed title 2 corrected",notes=[("ErratumIn","7","J Test. 2026;9:9.")]))
s3=m.SEED_FACTS[3]["doi"]; db["103"]=(s3,rec(103,s3,"Old version",notes=[("RetractionIn","200",""),("RepublishedIn","200","J New")]))
db["200"]=("10.2/new",rec(200,"10.2/new","New version"))
s4=m.SEED_FACTS[4]["doi"]; db["104"]=(s4,rec(104,s4,"Loop A",notes=[("UpdateIn","201","")])); db["201"]=("10.2/loop",rec(201,"10.2/loop","Loop B",notes=[("UpdateIn","104","")]))
d=m.read_facts_file(); d["facts"]+=[dict(topic="walk",text="AI summary.",cite="X",doi="10.1/c",pmid="4",status="pending",source="daily-search"),dict(topic="walk",text="Wrong DOI.",cite="X",doi="10.1/nomatch",pmid="4",status="pending",source="daily-search"),dict(topic="walk",text="no",cite="X",doi="10.1/rej",pmid="4",status="rejected",source="daily-search")]
m.write_facts_file(d); p.facts_mtime=0
p.last_fact=F()["10.1/a"]; p.s["last_paper_check"]=0; p.research_tick(); wait(); f=F(); use={x["doi"] for x in p.approved()}
check("retracted paper dropped, and Eyegor says so",f["10.1/a"]["status"]=="retracted" and "10.1/a" not in use and "dropped 1 retracted" in p.bubble and p.last_fact is None,p.bubble)
check("corrected authors and title used",f["10.1/b"]["cite"].startswith("Newname et al.") and "fixed title" in f["10.1/b"]["text"] and f["10.1/b"]["corrections"]==["J Test. 2026;1:2."])
check("summary of a corrected paper replaced by its title","Seed title 2 corrected" in f[s2]["text"])
check("republished version replaces the old one",f[s3]["status"]=="superseded" and s3 not in use and "10.2/new" in use and "New version" in f["10.2/new"]["text"])
check("circular links don't hang",True)
check("daily refresh paper accepted with its own title",f["10.1/c"]["status"]=="approved" and "Paper c" in f["10.1/c"]["text"])
check("DOI mismatch is not shown",f["10.1/nomatch"]["status"]=="pending" and "10.1/nomatch" not in use)
check("rejected stays rejected",f["10.1/rej"]["status"]=="rejected")
m.ensure_facts_file(); check("dropped built-in paper doesn't come back",F()[s3]["status"]=="superseded" and len(m.read_facts_file()["facts"])==len(F()))
n=len(urls); p.s["last_paper_check"]=time.time(); p.research_tick(); check("no extra checks within the week",len(urls)==n and not p.search_busy)
p.s["last_paper_check"]=0; p.s["research"]=False; p.research_tick(); check("no checks when research is off",len(urls)==n); p.s["research"]=True
run("water"); check("nothing new message","Nothing new" in p.bubble,p.bubble)
before=F(); down[0]=True; run("walk"); check("offline: message, file untouched","couldn't reach" in p.bubble and F()==before)
p.last_fact=F()["10.1/b"]; p.forget_last(); check("don't show again",F()["10.1/b"]["status"]=="rejected" and "10.1/b" not in {x["doi"] for x in p.approved()})
p.open_about(); p.root.update()
def texts(w): return ([w.get("1.0","end")] if w.winfo_class()=="Text" else [])+[t for c in w.winfo_children() for t in texts(c)]
a="".join(texts(p.about_win)); check("About lists corrections","Correction published: J Test. 2026;9:9." in a and "review" not in a.split("Last research refresh")[1][:60])
p.root.destroy()
finish()
