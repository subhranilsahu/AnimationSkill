"""The one character library (library/, or the folder in ANIMATION_LIBRARY), and the check that runs before any scene is drawn.
cast.py list                         every character
cast.py check NAME [NAME ...]        exit 3 if anyone is missing (prints who, and close matches)
cast.py prompt NAME "LOOK" [--view front34|poses|walk|mouth|eyes|side|any pose name] [--woman]    text for ChatGPT
cast.py add NAME FILE [--aliases a,b] [--look "..."] [--view V] [--replace]
cast.py cut NAME [--view V]          path of the transparent drawing
cast.py sheet OUT.jpg                named picture of the whole library"""
import argparse,datetime,difflib,json,os,re,sys
from pathlib import Path
import cv2
from drawings import key,read,save
L=Path(os.environ.get('ANIMATION_LIBRARY',Path(__file__).resolve().parents[1]/'library')); J=L/'library.json'
load=lambda:json.loads(J.read_text()) if J.exists() else {'characters':[]}
norm=lambda s:re.sub(r'\s+',' ',re.sub(r'[^a-z0-9]+',' ',s.lower())).strip()
TITLES={'shri','sri','shree','lord','maharaj','maharishi','maharshi','king','queen','raja','rani','mata','devi','rishi','sage','sant','ji','bhagwan','bhagvan','prince','princess'}
def index(d): return {norm(n):c for c in d['characters'] for n in [c['key'],c['name'],*c['aliases']]}
def find(name,d=None):
    """Exact name or alias; honorifics are ignored only when something is left. Never guesses."""
    ix=index(d or load()); n=norm(name)
    if n in ix: return ix[n]
    s=' '.join(w for w in n.split() if w not in TITLES); return ix.get(s) if s else None
def near(name,d): return sorted({index(d)[m]['name'] for m in difflib.get_close_matches(norm(name),index(d),3,.72)})
def store(p,im): p.parent.mkdir(parents=True,exist_ok=True); cv2.imwrite(str(p),im,[cv2.IMWRITE_WEBP_QUALITY,101])
def view(c,v='front34'):
    if v not in c['views']: raise SystemExit(f"{c['name']} has no '{v}' drawing. Make one: cast.py prompt \"{c['name']}\" \"same person\" --view {v}")
    return L/(c['file'] if v=='front34' else f"art/{c['key']}__{v}.webp")
def cut(name,v='front34'):
    c=find(name)
    if not c: raise SystemExit(f'not in the library: {name}')
    return view(c,v)                                                                                  # library drawings are stored already cut out
LOOK=("early 1990s hand-painted cel animation, thin dark ink line, soft warm pastel colours (peach, dusty rose, soft gold, orange, maroon) with one gentle shadow tone; very clean and crisp; no heavy black outline, no paper texture, no film grain; "
      "one plain flat backdrop colour that the character does not wear")
def prompt(name,look,v,woman):
    c=find(name); same=f"Use the attached picture of {name}. Draw the SAME character again: same face, hair, clothes, colours, jewellery, proportions and drawing style. "
    if v in SHEETS: return same+SHEETS[v].format(look=look)+" Plain flat backdrop, no text, no grain."
    if v!='front34': return same+f"New pose or view: {look}. One full-body figure, whole figure in frame, same size, feet flat on the ground, correct anatomy, five fingers on each hand, plain flat backdrop, no text."
    return (f"Use the attached picture only as the guide for drawing style: {LOOK}. Create a new image: one full-body figure, front three-quarter view, whole figure in frame, portrait 2:3, clearly different face, original design, not resembling any real person, no text. "
            f"CHARACTER: {name}. {look}"+(' Modest, dignified.' if woman else ' Dignified.'))
SHEETS={
 'poses':"One wide sheet with separate full-body figures standing side by side with clear space between them, all the same size and view, feet on one line, correct anatomy, five fingers on each hand. Only the arms and body language differ, left to right: {look}.",
 'walk':"One wide sheet with 6 separate full-body figures side by side with clear space between them, all the same size, walking in profile to the right, feet on one ground line, one walk cycle in order: right heel touches, right foot flat, left leg passes, left heel touches, left foot flat, right leg passes. {look}",
 'mouth':"The SAME picture, same framing, nothing changed except the mouth: {look}. The shape is small and gentle, no teeth, the head, eyes and lines stay exactly where they are.",
 'eyes':"The SAME picture, same framing, nothing changed except the eyelids: {look}. The head, brows and lines stay exactly where they are."}
def sheet(d,out):
    """Everyone by name on one page. Made again whenever someone is added."""
    from PIL import Image,ImageDraw
    from cel import _font
    W,H,N=300,450,10; cs=d['characters']; im=Image.new('RGB',(N*W,-(-len(cs)//N)*H),(238,238,238)); dr=ImageDraw.Draw(im); f=_font(22)
    for i,c in enumerate(cs):
        x,y=i%N*W,i//N*H; q=Image.open(L/c['file']).convert('RGBA'); q.thumbnail((290,400),Image.LANCZOS); im.paste(q,(x+(W-q.width)//2,y+405-q.height),q); dr.text((x+W/2,y+430),c['name'],font=f,fill=(50,40,50),anchor='mm')
    im.save(out,quality=85)
def main():
    p=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter); q=p.add_subparsers(dest='c',required=True)
    q.add_parser('list'); a=q.add_parser('check'); a.add_argument('names',nargs='+')
    a=q.add_parser('prompt'); a.add_argument('name'); a.add_argument('look'); a.add_argument('--view',default='front34'); a.add_argument('--woman',action='store_true')
    a=q.add_parser('add'); a.add_argument('name'); a.add_argument('file'); a.add_argument('--aliases',default=''); a.add_argument('--look',default=''); a.add_argument('--view',default='front34'); a.add_argument('--replace',action='store_true')
    a=q.add_parser('cut'); a.add_argument('name'); a.add_argument('--view',default='front34'); a=q.add_parser('sheet'); a.add_argument('out')
    o=p.parse_args(); d=load()
    if o.c=='list':
        for c in d['characters']: print(f"{c['name']:<20} {','.join(c['views']):<14} {', '.join(c['aliases'])}")
        print(len(d['characters']),'characters')
    elif o.c=='check':
        miss=[]
        for n in o.names:
            c=find(n,d); print(f"OK    {n} -> {c['name']} [{', '.join(c['views'])}]" if c else f"NEW   {n}"+(f"   (close: {', '.join(near(n,d))}; same person? then add the spelling to its aliases)" if near(n,d) else ''))
            if not c: miss.append(n)
        if miss: print('\nSTOP: tell the user these are new, get their yes, make them, add them, then run check again:',', '.join(miss)); sys.exit(3)
        print('\nCast complete. Drawing may start.')
    elif o.c=='prompt': print(prompt(o.name,o.look,o.view,o.woman))
    elif o.c=='cut': print(cut(o.name,o.view))
    elif o.c=='add':
        im=key(read(o.file)); c=find(o.name,d); al=[norm(x) for x in o.aliases.split(',') if x.strip()]
        if o.view!='front34':
            if not c: raise SystemExit('add the front34 drawing first')
            t=L/f"art/{c['key']}__{o.view}.webp"
            if t.exists() and not o.replace: raise SystemExit('that view exists; use --replace')
            store(t,im); c['views']=sorted(set(c['views'])|{o.view})
        elif c:
            if not o.replace: raise SystemExit(f"{o.name} is already in the library as {c['name']}. One drawing per character: use --replace to swap it.")
            store(L/c['file'],im); c['look']=o.look or c.get('look','')
            for v in [v for v in c['views'] if v!='front34']: (L/f"art/{c['key']}__{v}.webp").unlink(missing_ok=True)      # other views show the old design
            c['views']=['front34']; c.pop('face',None)
        else:
            ix=index(d); bad=[x for x in al if x in ix]
            if bad: raise SystemExit(f'alias already used: {bad}')
            k=norm(o.name).replace(' ','_'); c=dict(key=k,name=o.name.title(),number='',aliases=al,file=f'art/{k}.webp',views=['front34'],look=o.look,added=str(datetime.date.today())); store(L/c['file'],im); d['characters'].append(c)
        J.write_text(json.dumps(d,indent=1,ensure_ascii=False)); sheet(d,L/'characters.jpg'); print('saved',c['name'],c['views'])
    elif o.c=='sheet': sheet(d,o.out); print(o.out,len(d['characters']))
if __name__=='__main__': main()
