# Original calm ambient pad (placeholder bed) — 147 s, 44.1 kHz stereo
import numpy as np, wave, sys
sr=44100; T=float(sys.argv[1]); n=int(sr*T); t=np.arange(n)/sr
def note(m): return 440*2**((m-69)/12)
chords=[[57,60,64,69],[53,57,60,65],[48,55,60,64],[55,59,62,67]]  # Am F C G
L=np.zeros(n); R=np.zeros(n); seg=6.0
for k in range(int(T/seg)+1):
    s=int(k*seg*sr); e=min(n,int((k*seg+seg+2.5)*sr))
    if s>=n: break
    tt=t[s:e]-k*seg; env=np.minimum(1,tt/2.0)*np.clip((seg+2.5-tt)/2.5,0,1)
    for j,m in enumerate(chords[k%4]):
        f=note(m); v=sum(a*np.sin(2*np.pi*f*h*tt+j) for h,a in [(1,1),(2,.35),(3,.12)])
        trem=1+.15*np.sin(2*np.pi*.18*tt+j)
        L[s:e]+=v*env*trem*(.6+.1*j); R[s:e]+=v*env*trem*(.9-.1*j)
    # soft bass
    b=np.sin(2*np.pi*note(chords[k%4][0]-12)*tt)*env*.8; L[s:e]+=b; R[s:e]+=b
    # gentle bell melody note on each beat-ish
    for q in range(3):
        ts=q*2.0; bs=s+int(ts*sr); be=min(n,bs+int(2.5*sr))
        if bs>=n: continue
        u=t[bs:be]-t[bs]; m=chords[k%4][(q+k)%4]+12
        bell=np.sin(2*np.pi*note(m)*u)*np.exp(-u*2.2)*.5
        L[bs:be]+=bell*.7; R[bs:be]+=bell
fade=np.clip(np.minimum(t/2,(T-t)/3),0,1); L*=fade; R*=fade
mx=max(abs(L).max(),abs(R).max()); st=np.stack([L,R],1)/mx*.5
w=wave.open('music.wav','wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr)
w.writeframes((st*32767).astype('<i2').tobytes()); w.close()
