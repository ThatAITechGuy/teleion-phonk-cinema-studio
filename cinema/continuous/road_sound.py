"""Produce the on-board and road microphones. Engine order follows the wheel
speed curve. Wiper period and thunder cues use the same clock as the glass."""
import math,wave,subprocess,json,sys
from pathlib import Path
from functools import lru_cache
import numpy as np
from master import D,C
from long_audio import source
SR=24000
tau=2*np.pi
def smooth(x):
 x=np.clip(x,0,1)
 return x*x*(3-2*x)
def ease(a,b,x):return smooth((x-a)/(b-a))
def output(dst,rate=116):
 return subprocess.Popen(['ffmpeg','-nostdin','-loglevel','error','-y','-f','f32le','-ac','2','-ar',str(SR),'-i','-','-af','highpass=f=26,alimiter=limit=.82:level=false:latency=true','-ar','48000','-threads','1','-c:a','aac','-b:a',str(rate)+'k',str(dst)],stdin=subprocess.PIPE)
def stereo(a):return a[:,None]
def write(p,a):
 p.stdin.write(a.astype('<f4').tobytes())
def drive(seconds=3600,dest=C/'road-acoustics.m4a'):
 rng=np.random.default_rng(249034)
 keys=json.loads((D/'assets/speed.json').read_text())
 phase=0.
 x=np.arange(SR,dtype='f')/SR
 with output(dest,96) as p:
  for sec in range(seconds):
   at=sec%300
   take=sec//300
   j=max(k for k,line in enumerate(keys) if line[0]<=at)
   t=x+at
   # Handle fractional shift points inside individual seconds.
   def eval_motion(j):
      t0,v0,s0=keys[j];t1,v1,_=keys[j+1];q=(t-t0)/(t1-t0);u=np.clip(q,0,1)
      v=v0+(v1-v0)*smooth(q)
      a=(v1-v0)*6*u*(1-u)/(t1-t0)
      s=s0+(t1-t0)*u*(v0+(v1-v0)*u**2*(1-u*.5))
      return v,a,s
   v,a,s=eval_motion(j)
   if keys[j+1][0]<at+1:
      cut=t>keys[j+1][0]
      for dst,src in zip((v,a,s),eval_motion(j+1)):dst[cut]=src[cut]
   speed=v/27
   on=ease(3.2,3.6,t)*(1-ease(296.3,297.2,t))
   ratio=4.63-1.51*ease(7.6,8.48,v)-1.10*ease(13.9,14.9,v)-.512*ease(20.,21.35,v)-.35*ease(25,26,v)
   rpm=(784+np.maximum(0,v*ratio*81.96-635)+918*np.exp(-((t-4.11)/.45)**2)+850*np.maximum(a,0))
   rpm+=9*np.sin(t*12.64)+17*np.sin(t*3.6)+202*np.exp(-((t-12.43)/.49)**2)
   ph=np.cumsum(rpm,dtype='d')*tau/(60*SR)+phase
   phase=ph[-1]%(tau*2)
   load=.74+.38*speed+.94*np.maximum(a,0)
   engine=np.tanh((.51*np.sin(ph*3+.06*np.sin(ph*1.5))+.24*np.sin(ph*6)+.14*np.sin(ph*9+.6)+.113*np.sin(ph*12)+.08*np.sin(ph*4.5)+.037*np.sin(ph*18))*load)
   turbo=np.sin(ph*28)*.035*np.maximum(0,a)
   pipe=.22*np.sin(ph*1.5+.51*np.sin(ph*3))+.13*np.sin(ph*2)
   mono=on*(engine+turbo+pipe)
   echo=(ease(630,665,s)*(1-ease(1532,1566,s))+ease(4084,4114,s)*(1-ease(4927,4956,s))+.41*(1-ease(78,129,s)))
   pan=.16*np.sin(t*.73+take)
   dry=np.stack([mono*(1-pan),mono*(1+pan)],1)
   if sec==0:tail=np.zeros((SR,2))
   history=np.concatenate((tail,dry));tail=dry
   for i,(delay,gain) in enumerate([(1091,.23),(1689,.18),(3557,.114),(6491,.08)]):
     dry=dry+history[SR-delay:2*SR-delay,::-1 if i%2 else 1]*gain*stereo(echo)
   # Tire wash, with a wide soft tail through underpasses.
   raw=rng.standard_normal((SR+300,2),dtype='f')
   c=np.cumsum(raw,axis=0)
   wind=(c[300:]-c[210:-90])*.117
   tread=(c[300:]-c[288:-12])*.3
   wash=((wind*.59+tread*.31)*stereo(speed)+raw[300:]*.042)*.017
   gain=.043+.008*np.cos(take*1.3)
   if at<15 or at>=292:gain*=1.7
   result=dry*gain+wash*(1+.26*stereo(echo))
   result*=stereo(ease(0,1,t)*(1-ease(298,300,t)))
   write(p,result)
   if sec%300==299:print('Road mix',sec+1,flush=True)
 if p.returncode:raise RuntimeError('Audio failed')
def storm(seconds=3600,dest=C/'storm.m4a'):
 rng=np.random.default_rng(249122)
 config=json.loads((D/'assets/weather.json').read_text())
 raw=source('storm');src=raw.reshape(-1,2,2).mean(axis=1)
 del raw
 x=np.arange(SR,dtype='f')/SR
 with output(dest,132) as p:
  for sec in range(seconds):
   at=sec%120
   lap=sec//120
   t=at+x
   def integral(a,b):
      w=np.clip((t-a)/(b-a),0,1)
      return (b-a)*(w**3-.5*w**4)+np.maximum(t-b,0)
   total=.215*t+.685*integral(1,31)-.24*integral(40,55)+.28*integral(67,83)-.69*integral(91,116)
   angle=tau*config['freq']*(t*.35+.74*total)
   speed=np.abs(np.sin(angle))
   pcm=src[at*SR:(at+1)*SR]
   # Cross the outer edges under a low continuous spray layer.
   gate=.82*ease(0,.41,t)*(1-ease(119.62,120,t))
   main=pcm*stereo(gate)
   noise=rng.standard_normal((SR+150,2),dtype='f')
   a=np.cumsum(noise,axis=0)
   deep=(a[150:]-a[30:-120])*.095
   swish=(a[150:]-a[127:-23])*.199
   light=noise[150:]
   sound=swish*stereo(speed**1.8*.011)+deep*.012+light*.0018
   buf=src[31*SR:44*SR]
   q=(sec*SR+np.arange(SR)+int(.57*lap*SR))%len(buf)
   layer=buf[q,::-1]*stereo(ease(0,1700,q)*(1-ease(len(buf)-1700,len(buf),q)))
   out=.636*np.tanh(main*6.3)+sound+layer*(.72+.23*math.cos(lap))
   write(p,out*stereo(np.minimum(1,(t+lap*120)*.72)*np.clip((seconds-sec-x)/3,0,1)))
   if at==119:print('Storm mix',sec+1,flush=True)
 if p.returncode:raise RuntimeError('Storm encoder failed')
if __name__=='__main__':
 globals()[sys.argv[1]]()
