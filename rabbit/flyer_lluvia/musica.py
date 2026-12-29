"""Pista original para el reel de delivery: beat 120 BPM (bombo, palmas, hi-hat, bajo y acordes)
más efectos de transición (whoosh) y 'pop' cuando aparece el conejo.  Uso: python3 musica.py salida.wav dur"""
import sys, wave, numpy as np
SR=48000; DUR=float(sys.argv[2]); N=int(SR*DUR); BEAT=0.5
out=np.zeros(N); rng=np.random.default_rng(3)
def add(sig,t,g=1.0):
    i=int(t*SR); j=min(N,i+len(sig))
    if i<N: out[i:j]+=sig[:j-i]*g
def env(n,a=.002,d=.2):
    t=np.arange(n)/SR; return np.minimum(1,t/a)*np.exp(-t/d)
def kick():
    n=int(.35*SR); t=np.arange(n)/SR; f=48+90*np.exp(-t*28); return np.sin(2*np.pi*np.cumsum(f)/SR)*env(n,.001,.16)
def clap():
    n=int(.25*SR); s=rng.standard_normal(n); s=np.convolve(s,np.ones(6)/6,'same')-np.convolve(s,np.ones(40)/40,'same'); return s*env(n,.001,.07)*1.6
def hat(d=.035):
    n=int(.12*SR); s=rng.standard_normal(n); s=s-np.convolve(s,np.ones(8)/8,'same'); return s*env(n,.0005,d)*.35
def saw(f,dur,g=1):
    n=int(dur*SR); t=np.arange(n)/SR; x=sum(np.sin(2*np.pi*f*k*t)/k for k in range(1,9)); return x*g
def bass(f,dur):
    n=int(dur*SR); t=np.arange(n)/SR; x=np.sin(2*np.pi*f*t)+.35*np.sin(4*np.pi*f*t); return x*env(n,.004,dur*.6)*.55
def stab(fs,dur=.22):
    n=int(dur*SR); return sum(saw(f,dur) for f in fs)*env(n,.003,.09)*.07
def whoosh(dur=.45):
    n=int(dur*SR); s=rng.standard_normal(n); t=np.arange(n)/n
    k=np.exp(-((t-.6)/.25)**2); y=np.zeros(n); a=0
    for i in range(n):  # paso bajo que se abre
        c=.02+.25*k[i]; a+=c*(s[i]-a); y[i]=a
    return y*k*1.6
def pop():
    n=int(.12*SR); t=np.arange(n)/SR; f=500+1400*t/ .12; return np.sin(2*np.pi*np.cumsum(f)/SR)*env(n,.001,.04)*.6
# progresión Am - F - C - G (un compás cada una)
prog=[(110,[220,261.6,329.6]),(87.3,[174.6,220,261.6]),(130.8,[261.6,329.6,392]),(98,[196,246.9,293.7])]
nb=int(DUR/BEAT)
for b in range(nb):
    t=b*BEAT; bar=b//4; root,ch=prog[bar%4]
    if t>DUR-1.0: break
    if b>=2 or True: add(kick(),t,.9)
    if b%2==1: add(clap(),t,.55)
    for h in (0,.25): add(hat(.05 if h else .03),t+h,1)
    add(bass(root,.24),t+.25); add(bass(root,.2),t)
    if b%4 in (0,2): add(stab(ch),t+.25)
    if b%4==3: add(stab(ch),t+.375)
# efectos
for tt in (0.85,2.4,3.4): add(whoosh(),tt,.5)
# lluvia de fondo (ruido filtrado suave)
r=np.random.default_rng(1).standard_normal(N); r=np.convolve(r,np.ones(6)/6,"same"); out+=r*.05
for tt in (0.1,4.5): add(pop(),tt)
add(pop(),1.2,.6)
# golpe final
add(kick(),DUR-1.0,1.2); add(stab([220,261.6,329.6,440],1.2)*np.exp(-np.arange(int(1.2*SR))/SR/0.5)*4,DUR-1.0,1)
out=np.tanh(out*1.2); out/=np.max(np.abs(out))*1.12
fade=int(.4*SR); out[-fade:]*=np.linspace(1,0,fade)
st=np.stack([out,out],1)
with wave.open(sys.argv[1],'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st*32767).astype(np.int16).tobytes())
