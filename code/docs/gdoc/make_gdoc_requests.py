import docx, json, sys
from docx.table import Table
from docx.text.paragraph import Paragraph
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
d=docx.Document(sys.argv[1])
U=lambda s: len(s.encode('utf-16-le'))//2
reqs=[]; cur=1
def sid(p):
    ps=p._p.pPr
    s=ps.find(W+'pStyle') if ps is not None else None
    n=ps.find(W+'numPr') if ps is not None else None
    return (s.get(W+'val') if s is not None else None, n is not None)
def clean(t): return t.replace('\u000b',' ').replace('\r',' ')
def add_para(p):
    global cur
    st,bul=sid(p)
    if p._p.findall('.//'+W+'drawing'):
        text='[그림은 Word 원고 파일(202232044_임준형_Manuscript.docx)에 있습니다]'; runs=[(text,False)]
    else:
        runs=[(clean(r.text),bool(r.bold)) for r in p.runs]; text=''.join(t for t,_ in runs)
    if not text.strip() and st is None: 
        return
    reqs.append({'insertText':{'location':{'index':cur},'text':text+'\n'}})
    a,b=cur,cur+U(text)+1
    nst={'Title':'TITLE','Heading1':'HEADING_1','Heading2':'HEADING_2'}.get(st,'NORMAL_TEXT')
    if nst!='NORMAL_TEXT': reqs.append({'updateParagraphStyle':{'range':{'startIndex':a,'endIndex':b-1},'paragraphStyle':{'namedStyleType':nst},'fields':'namedStyleType'}})
    pos=a
    for t,bd in runs:
        if bd and t: reqs.append({'updateTextStyle':{'range':{'startIndex':pos,'endIndex':pos+U(t)},'textStyle':{'bold':True},'fields':'bold'}})
        pos+=U(t)
    if text.startswith('표 ') or text.startswith('그림 '):
        reqs.append({'updateTextStyle':{'range':{'startIndex':a,'endIndex':b-1},'textStyle':{'bold':True},'fields':'bold'}})
    if bul:
        reqs.append({'createParagraphBullets':{'range':{'startIndex':a,'endIndex':b-1},'bulletPreset':'BULLET_DISC_CIRCLE_SQUARE'}})
        reqs.append({'deleteParagraphBullets':{'range':{'startIndex':b,'endIndex':b}}}) if False else None
    cur=b
def add_table(t):
    global cur
    R=len(t.rows); C=len(t.columns)
    cells=[]
    for r in range(R):
        row=[]; seen=[]
        for c in range(C):
            tc=t.cell(r,c)._tc
            row.append('' if any(tc is x for x in seen) else clean(t.cell(r,c).text)); seen.append(tc)
        cells.append(row)
    reqs.append({'insertTable':{'rows':R,'columns':C,'location':{'index':cur}}})
    T=cur+1
    P=lambda r,c: T+3+r*(1+2*C)+2*c
    for r in reversed(range(R)):
        for c in reversed(range(C)):
            if cells[r][c]: reqs.append({'insertText':{'location':{'index':P(r,c)},'text':cells[r][c]}})
    off=0
    for c in range(C):
        s=P(0,c)+off; L=U(cells[0][c])
        if L: reqs.append({'updateTextStyle':{'range':{'startIndex':s,'endIndex':s+L},'textStyle':{'bold':True},'fields':'bold'}})
        off+=L
    total=sum(U(x) for row in cells for x in row)
    cur=T+1+R*(1+2*C)+1+total
for el in d.element.body.iterchildren():
    if el.tag==W+'p': add_para(Paragraph(el,d))
    elif el.tag==W+'tbl': add_table(Table(el,d))
reqs=[r for r in reqs if r]
bold=[r for r in reqs if 'updateTextStyle' in r]; rest=[r for r in reqs if 'updateTextStyle' not in r]
groups=[]; g=[]
for r in rest:
    if 'insertTable' in r or ('insertText' in r and r['insertText']['location']['index']!=None and g and 'insertTable' in g[0] and r['insertText']['text'] and not r['insertText']['text'].endswith('\n')):
        if 'insertTable' in r:
            if g: groups.append(g)
            g=[r]; continue
        g.append(r); continue
    if g and 'insertTable' in g[0]: groups.append(g); g=[]
    g.append(r)
if g: groups.append(g)
chunks=[]; c=[]
for g in groups:
    if c and len(json.dumps(c+g,ensure_ascii=False))>22000: chunks.append(c); c=[]
    c=c+g
chunks.append(c)
chunks.append([{'updateTextStyle':{'range':{'startIndex':1,'endIndex':cur-1},'textStyle':{'bold':False},'fields':'bold'}}]+bold)
for i,c in enumerate(chunks): json.dump(c,open(f'chunk{i}.json','w'),ensure_ascii=False)
print([len(json.dumps(c,ensure_ascii=False)) for c in chunks])
# chunk at boundaries (never split inside a table group: cut only right before insertText at top-level cur that starts a paragraph) — simple: cut every ~N reqs at an 'insertText' whose preceding req isn't part of a table fill
json.dump(reqs,open('reqs.json','w'),ensure_ascii=False)
print(len(reqs),'requests, final cur',cur, 'chars',sum(len(json.dumps(r,ensure_ascii=False)) for r in reqs))
