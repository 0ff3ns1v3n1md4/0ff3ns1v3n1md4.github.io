#!/usr/bin/env python3
"""Generate a SHA-256 circuit; all runtime hashing is performed by CSS."""
from pathlib import Path
import struct
import re
import argparse
ROOT=Path(__file__).resolve().parent
IV=[0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19]
K=[int(x,16) for x in '''428a2f98 71374491 b5c0fbcf e9b5dba5 3956c25b 59f111f1 923f82a4 ab1c5ed5 d807aa98 12835b01 243185be 550c7dc3 72be5d74 80deb1fe 9bdc06a7 c19bf174 e49b69c1 efbe4786 0fc19dc6 240ca1cc 2de92c6f 4a7484aa 5cb0a9dc 76f988da 983e5152 a831c66d b00327c8 bf597fc7 c6e00bf3 d5a79147 06ca6351 14292967 27b70a85 2e1b2138 4d2c6dfc 53380d13 650a7354 766a0abb 81c2c92e 92722c85 a2bfe8a1 a81a664b c24b8b70 c76c51a3 d192e819 d6990624 f40e3585 106aa070 19a4c116 1e376c08 2748774c 34b0bcb5 391c0cb3 4ed8aa4a 5b9cca4f 682e6ff3 748f82ee 78a5636f 84c87814 8cc70208 90befffa a4506ceb bef9a3f7 c67178f2'''.split()]
regs=set(); css=[]
def v(name): return f'var(--{name})'
def calc(expr): return f'calc({expr})'
def mod(expr,n=65536): return f'mod({calc(expr)}, {n})'
def floor(expr): return f'round(down, {calc(expr)}, 1)'
def rule(selector, d):
    regs.update(d); css.append(selector+' {\n'+''.join(f'  --{k}: {val};\n' for k,val in d.items())+'}\n')
def pair(name,word): return {name+'l':word&65535,name+'h':word>>16}
def refpair(dst,src): return {dst+p:v(src+p) for p in 'lh'}
def extract(src,i): return mod(floor(f'{v(src+("l" if i<16 else "h"))} / {1<<(i%16)}'),2)
def bit(src,i): return v(f'{src}b{i}') if 0<=i<32 else '0'
def xor(*args): return mod(' + '.join(args),2)
def sigma(src,i,rot,shift=None): return xor(*(bit(src,(i+r)%32) for r in rot),*([bit(src,i+shift)] if shift is not None else []))
def compose(dst,func): return {dst+p:calc(' + '.join(f'{func(i)} * {1<<(i%16)}' for i in range(start,start+16))) for p,start in [('l',0),('h',16)]}
def sumwords(dst,*srcs):
    lo=' + '.join(v(s+'l') for s in srcs); hi=' + '.join(v(s+'h') for s in srcs)
    return {dst+'raw':calc(lo),dst+'l':mod(v(dst+'raw')),dst+'h':mod(hi+' + '+floor(v(dst+'raw')+' / 65536'))}
# Each compression round is a pair of nested nodes. Typed values are frozen at
# computed-value time and inherited, so no exponential textual substitution.
state='abcdefgh'
roundops={}
for s in 'abcefg':
    for i in range(32): roundops[f'{s}b{i}']=extract(s,i)
roundops.update(compose('big0',lambda i:sigma('a',i,[2,13,22])))
roundops.update(compose('big1',lambda i:sigma('e',i,[6,11,25])))
roundops.update(compose('ch',lambda i:calc(f'{bit("e",i)} * {bit("f",i)} + (1 - {bit("e",i)}) * {bit("g",i)}')))
roundops.update(compose('maj',lambda i:floor(f'({bit("a",i)} + {bit("b",i)} + {bit("c",i)}) / 2')))
roundops.update(sumwords('t1','h','big1','ch','k','wt'))
roundops.update(sumwords('t2','big0','maj'))
roundops.update(sumwords('na','t1','t2'))
roundops.update(sumwords('ne','d','t1'))
rule('.round',roundops)
expand={}
for s in ['s15','s2']:
    for i in range(32): expand[f'{s}b{i}']=extract(s,i)
expand.update(compose('small0',lambda i:sigma('s15',i,[7,18],3)))
expand.update(compose('small1',lambda i:sigma('s2',i,[17,19],10)))
expand.update(sumwords('wt','s16','small0','s7','small1'))
rule('.expand',expand)
# Capture shifted state on parent before commit: assignments on same element
# must never read a variable also being overwritten on that element.
rule('.round',{**{f'n{s}{p}':v(f'{old}{p}') for s,old in zip('bcdfgh','abc efg'.replace(' ','')) for p in 'lh'}})
rule('.commit',{k+p:v('n'+k+p) for k in state for p in 'lh'})
rule('.feed',{k:val for s in state for k,val in sumwords('o'+s,'i'+s,s).items()})
rule('.block',{**{s+p:v('i'+s+p) for s in state for p in 'lh'}})
# Register all externally supplied or referenced operands as well.
regs.update(s+p for s in ['i'+s for s in state]+['w'+str(i) for i in range(16)]+['k','wt','s15','s2','s16','s7'] for p in 'lh')
for n in range(16):
    rule(f'.store{n}',refpair(f'w{n}','wt'))

def attrs(d): return ' style="'+''.join(f'--{k}:{val};' for k,val in d.items())+'"' if d else ''
def node(cls,d=None): return f'<div class="{cls}"{attrs(d or {})}>'
def initstate(source=None):
    return {k:val for s,w in zip(state,IV) for k,val in (pair('i'+s,w) if source is None else refpair('i'+s,source+s)).items()}
def words(data): return list(struct.unpack('>16I',data))
def padded(data): return data+b'\x80'+bytes((55-len(data))%64)+struct.pack('>Q',len(data)*8)
def wordprops(ws): return {k:val for i,w in enumerate(ws) for k,val in (pair(f'w{i}',w) if isinstance(w,int) else refpair(f'w{i}',w)).items()}
def block(ws,source=None):
    out=[node('block',initstate(source)|wordprops(ws))]
    for t,k in enumerate(K):
        d=pair('k',k)
        if t<16: d.update(refpair('wt',f'w{t}'))
        else:
            for label,off in [('s16',16),('s15',15),('s7',7),('s2',2)]: d.update(refpair(label,f'w{(t-off)%16}'))
        out.append(node('round'+(' expand' if t>=16 else ''),d))
        out.append(node('commit'+(f' store{t%16}' if t>=16 else '')))
    out.append(node('feed'))
    return '\n'.join(out),130 # block + 128 round/commit + feed

def digest_markup(label, reverse=False):
    if reverse:
        # output Bitcoin display order, byte-reversed across digest
        pieces=[]
        for s in reversed(state):
            for p in 'lh':
                for shift in (0,8):
                    expr=mod(floor(f'{v("o"+s+p)} / {1<<shift}'),256)
                    pieces.append(f'<span class="byte" style="--digit:{expr}"></span>')
    else: pieces=[f'<span class="limb" style="--digit:{v("o"+s+p)}"></span>' for s in state for p in 'hl']
    sparkle='<svg class="sparkle" aria-hidden="true" focusable="false" width="16" height="16" viewBox="0 0 16 16"><path d="M9.6 2.279a.426.426 0 0 1 .8 0l.407 1.112a6.386 6.386 0 0 0 3.802 3.802l1.112.407a.426.426 0 0 1 0 .8l-1.112.407a6.386 6.386 0 0 0-3.802 3.802l-.407 1.112a.426.426 0 0 1-.8 0l-.407-1.112a6.386 6.386 0 0 0-3.802-3.802L4.279 8.4a.426.426 0 0 1 0-.8l1.112-.407a6.386 6.386 0 0 0 3.802-3.802L9.6 2.279Zm-4.267 8.837a.178.178 0 0 1 .334 0l.169.464a2.662 2.662 0 0 0 1.584 1.584l.464.169a.178.178 0 0 1 0 .334l-.464.169a2.662 2.662 0 0 0-1.584 1.584l-.169.464a.178.178 0 0 1-.334 0l-.169-.464a2.662 2.662 0 0 0-1.584-1.584l-.464-.169a.178.178 0 0 1 0-.334l.464-.169a2.662 2.662 0 0 0 1.584-1.584l.169-.464ZM2.8.14a.213.213 0 0 1 .4 0l.203.556a3.2 3.2 0 0 0 1.901 1.901l.556.203a.213.213 0 0 1 0 .4l-.556.203a3.2 3.2 0 0 0-1.901 1.901L3.2 5.86a.213.213 0 0 1-.4 0l-.203-.556A3.2 3.2 0 0 0 .696 3.403L.14 3.2a.213.213 0 0 1 0-.4l.556-.203A3.2 3.2 0 0 0 2.597.696L2.8.14Z"/></svg>'
    return f'<section class="result" data-digest="{label}"><div class="eyebrow"><span>{label}</span>{sparkle}</div><div class="digest">'+''.join(pieces)+'</div></section>'

# Inputs selected via radio: write padded words into inherited source variables.
# The circuit receives these as input, not precomputed hashes.
vectors=[('empty',b''),('abc',b'abc'),('fox',b'The quick brown fox jumps over the lazy dog'),('55 bytes',b'a'*55)]
selectors=[]; labels=[]
for i,(label,data) in enumerate(vectors):
    labels.append(f'<label><input name="vector" type="radio" id="v{i}"'+(' checked' if i==1 else '')+f'> {label}</label>')
    rule(f'main:has(#v{i}:checked)',{k:val for n,w in enumerate(words(padded(data))) for k,val in pair(f'p{n}',w).items()})
body,count=block([f'p{i}' for i in range(16)])
sha_panel='<h2>Single-block SHA-256</h2><p>Choose a message (0–55 bytes). The 64 rounds run in CSS.</p><div class="choices">'+''.join(labels)+'</div>'+body+digest_markup('SHA-256')+'</div>'*count+'<p class="note">The message padding is prepared when building this page; no digest is embedded.</p>'
# Bitcoin historical block only, offline. Allow nonce increment by one as a
# comparison vector; no search, no network, no wallet, no monetary claims.
header=bytes.fromhex('01000000'+'00'*32+'3ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a'+'29ab5f49'+'ffff001d'+'1dac2b7c')
assert len(header)==80
p=padded(header)
for i,nonce in enumerate([2083236893,2083236894]):
    word=int.from_bytes(struct.pack('<I',nonce),'big');rule(f'main:has(#n{i}:checked)',pair('nonce',word))
first,c1=block(words(p[:64]))
second_words=words(p[64:]);second_words[3]='nonce'
second,c2=block(second_words,'o')
third,c3=block(['o'+s for s in state]+[0x80000000]+[0]*6+[256])
bitcoin_panel='<h2>Historical Bitcoin header</h2><p>80-byte genesis header, two compression blocks followed by one compression block for the second SHA-256. Change the nonce to see a different digest.</p><div class="choices"><label><input type="radio" name="nonce" id="n0" checked> 2083236893 (historical)</label><label><input type="radio" name="nonce" id="n1"> 2083236894</label></div>'+first+second+digest_markup('First SHA-256')+third+digest_markup('SHA-256d')+digest_markup('Bitcoin display order',True)+'</div>'*(c1+c2+c3)+'<p class="note">Offline verification of a historical block, not live block discovery.</p>'
style='''*{box-sizing:border-box}body{margin:0;background:#10151c;color:#e2e8f0;font:16px/1.6 system-ui,sans-serif}main{max-width:760px;padding:44px 24px;margin:auto}h1{font-size:clamp(30px,6vw,52px);line-height:1.1;margin:12px 0}h2{font-size:20px;margin:28px 0 6px}p{color:#acbac9}a{color:#7dd3fc}nav{display:flex;gap:18px;flex-wrap:wrap}.eyebrow{font:12px monospace;color:#8ba6bc;letter-spacing:1px}.choices{display:flex;flex-wrap:wrap;gap:10px;margin:18px 0}.choices label{border:1px solid #42556a;border-radius:8px;padding:8px 12px;cursor:pointer}.choices label:has(:checked){background:#163c3d;border-color:#5eead4}input{accent-color:#5eead4}.result{margin:14px 0;padding:18px;border:1px solid #334155;border-radius:12px;background:#17232e}.digest{font:clamp(14px,3vw,21px)/1.65 monospace;color:#a7f3d0;overflow-wrap:anywhere;word-break:break-all}.note{font-size:13px}.round,.commit,.block,.feed{display:contents}
@counter-style hex4{system:numeric;symbols:"0" "1" "2" "3" "4" "5" "6" "7" "8" "9" "a" "b" "c" "d" "e" "f";pad:4 "0"}
@counter-style hex2{system:numeric;symbols:"0" "1" "2" "3" "4" "5" "6" "7" "8" "9" "a" "b" "c" "d" "e" "f";pad:2 "0"}
.limb,.byte{counter-reset:digit var(--digit)}.limb::after{content:counter(digit,hex4)}.byte::after{content:counter(digit,hex2)}
.result .eyebrow{display:flex;align-items:center;gap:8px}.sparkle{flex:none;color:#a7f3d0;fill:currentColor;transform-origin:center;animation:sparkle-pop .65s ease-out 1}@keyframes sparkle-pop{0%{transform:scale(.45) rotate(-12deg);opacity:.35}55%{transform:scale(1.18) rotate(6deg);opacity:1}100%{transform:scale(1) rotate(0);opacity:.9}}@media(prefers-reduced-motion:reduce){.sparkle{animation:none}}
'''
regs.add('digit')
stylesheet=style+'\n'+''.join(f'@property --{n} {{ syntax: "<integer>"; inherits: true; initial-value: 0; }}\n' for n in sorted(regs))+'\n'+''.join(css)

def render(obfuscate=False):
    html=(ROOT/'index.html').read_text().replace('<!-- CSS -->',stylesheet).replace('<!-- SHA -->',sha_panel).replace('<!-- BITCOIN -->',bitcoin_panel)
    if obfuscate:
        mapping={name:f'--x{i:x}' for i,name in enumerate(sorted(regs-{'digit'}))}
        html=re.sub(r'--([a-zA-Z][a-zA-Z0-9_-]*)',lambda m:mapping.get(m.group(1),m.group(0)),html)
        html=re.sub(r'/\*.*?\*/','',html,flags=re.S)
        html=re.sub(r'\n[ \t]*',' ',html)
    return html

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--obfuscate',action='store_true')
    parser.add_argument('--output',type=Path,default=ROOT/'dist'/'index.html')
    args=parser.parse_args()
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(render(args.obfuscate),encoding='utf-8')
    print(f'Generated {len(regs)} typed properties; {args.output.stat().st_size:,} bytes')
