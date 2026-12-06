import numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
rng=np.random.default_rng(42)
N=48*60  # 48 h, 1 min step
t=np.arange(N)
hour=(t/60)%24
# environment
sun=np.clip(np.sin((hour-6)/12*np.pi),0,None)
cloud=np.clip(1-0.6*np.abs(np.convolve(rng.normal(0,1,N),np.ones(90)/90,'same'))*3,0.3,1)
light_nat=900*sun*cloud
temp_out=18+9*np.sin((hour-9)/24*2*np.pi)
temp=np.zeros(N);soil=np.zeros(N);light=np.zeros(N)
fan=np.zeros(N,int);pump=np.zeros(N,int);lamp=np.zeros(N,int)
temp[0]=24;soil[0]=40
for i in range(1,N):
    # actuators (hysteresis) based on previous reading
    f=fan[i-1]; p=pump[i-1]; l=lamp[i-1]
    if temp[i-1]>30: f=1
    elif temp[i-1]<27: f=0
    if soil[i-1]<30: p=1
    elif soil[i-1]>45: p=0
    if light[i-1]<300 and 6<=hour[i]<=20: l=1
    elif light[i-1]>600 or not(6<=hour[i]<=20): l=0
    fan[i],pump[i],lamp[i]=f,p,l
    light[i]=light_nat[i]+250*l+rng.normal(0,8)
    greenhouse_eq=temp_out[i]+10*light_nat[i]/900+3*l
    temp[i]=temp[i-1]+0.03*(greenhouse_eq-temp[i-1])-0.12*f*(temp[i-1]-temp_out[i])/10+rng.normal(0,0.05)
    soil[i]=soil[i-1]-0.012-0.0006*max(temp[i-1]-20,0)+0.35*p+rng.normal(0,0.03)
light[0]=light_nat[0]
df=pd.DataFrame(dict(minute=t,hour=hour.round(2),temperature_C=temp.round(2),soil_moisture_pct=soil.round(2),light_lux=light.round(1),fan=fan,pump=pump,lamp=lamp))
df.to_csv("out/greenhouse_sim_telemetry.csv",index=False)
stats=dict(
 tmin=temp.min(),tmax=temp.max(),smin=soil.min(),smax=soil.max(),
 fan_pct=fan.mean()*100,pump_pct=pump.mean()*100,lamp_pct=lamp.mean()*100,
 pump_cycles=int(((np.diff(pump))==1).sum()),fan_cycles=int(((np.diff(fan))==1).sum()),lamp_cycles=int(((np.diff(lamp))==1).sum()),
 t_over32=(temp>32).mean()*100, soil_below25=(soil<25).mean()*100)
print(stats)
# no-control baseline for comparison
tb=np.zeros(N);sb=np.zeros(N);tb[0]=24;sb[0]=40
for i in range(1,N):
    tb[i]=tb[i-1]+0.03*(temp_out[i]+10*light_nat[i]/900-tb[i-1])+rng.normal(0,0.05)
    sb[i]=max(sb[i-1]-0.012-0.0006*max(tb[i-1]-20,0)+rng.normal(0,0.03),0)
print("baseline over32 %.1f soil<25 %.1f tmax %.1f smin %.1f"%((tb>32).mean()*100,(sb<25).mean()*100,tb.max(),sb.min()))
import json;json.dump({k:float(v) for k,v in stats.items()}|{"base_over32":float((tb>32).mean()*100),"base_soil25":float((sb<25).mean()*100),"base_tmax":float(tb.max()),"base_smin":float(sb.min())},open("out/stats.json","w"))
h=t/60
fig,ax=plt.subplots(4,1,figsize=(9,9),sharex=True)
ax[0].plot(h,temp,color="#c0392b",label="with control");ax[0].plot(h,tb,color="gray",ls="--",lw=1,label="no control")
ax[0].axhline(30,color="k",lw=.7,ls=":");ax[0].axhline(27,color="k",lw=.7,ls=":");ax[0].set_ylabel("Temperature, °C");ax[0].legend(loc="upper right",fontsize=8)
ax[1].plot(h,soil,color="#2471a3",label="with control");ax[1].plot(h,sb,color="gray",ls="--",lw=1,label="no control")
ax[1].axhline(30,color="k",lw=.7,ls=":");ax[1].axhline(45,color="k",lw=.7,ls=":");ax[1].set_ylabel("Soil moisture, %");ax[1].legend(loc="upper right",fontsize=8)
ax[2].plot(h,light,color="#d4ac0d");ax[2].axhline(300,color="k",lw=.7,ls=":");ax[2].set_ylabel("Light, lux")
ax[3].step(h,fan+2.4,color="#17a589",label="Fan");ax[3].step(h,pump+1.2,color="#2471a3",label="Pump");ax[3].step(h,lamp,color="#d4ac0d",label="Lamp")
ax[3].set_yticks([0.5,1.7,2.9]);ax[3].set_yticklabels(["Lamp","Pump","Fan"]);ax[3].set_xlabel("Time, hours");
for a in ax:a.grid(alpha=.3)
plt.tight_layout();plt.savefig("out/fig_sim_results.png",dpi=170);plt.close()
# block diagram / circuit
fig,ax=plt.subplots(figsize=(10,5.6));ax.set_xlim(0,10);ax.set_ylim(0,6);ax.axis("off")
def box(x,y,w,h,txt,c):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle="round,pad=0.05",fc=c,ec="k"));ax.text(x+w/2,y+h/2,txt,ha="center",va="center",fontsize=9)
def arr(x1,y1,x2,y2,l=""):
    ax.add_patch(FancyArrowPatch((x1,y1),(x2,y2),arrowstyle="-|>",mutation_scale=12))
    if l: ax.text((x1+x2)/2,(y1+y2)/2+.12,l,fontsize=7,ha="center")
box(0.2,4.2,2.2,0.9,"Temperature sensor\n(TMP36 / DHT22)","#fadbd8")
box(0.2,2.7,2.2,0.9,"Soil moisture sensor\n(analog)","#d6eaf8")
box(0.2,1.0,2.2,0.9,"Light sensor\n(LDR + 10 kΩ divider)","#fcf3cf")
box(3.8,2.0,2.4,2.4,"Arduino Uno\n\nControl program\n(thresholds +\nhysteresis)","#d5f5e3")
box(7.6,4.2,2.2,0.9,"Relay 1 → DC fan","#d1f2eb")
box(7.6,2.7,2.2,0.9,"Relay 2 → water pump","#d6eaf8")
box(7.6,1.0,2.2,0.9,"Relay 3 → LED lamp","#fcf3cf")
box(3.8,0.2,2.4,0.7,"Status LEDs + push button\n(D8–D10, D2)","#f2f3f4")
arr(2.4,4.65,3.8,3.9,"A0");arr(2.4,3.15,3.8,3.2,"A1");arr(2.4,1.45,3.8,2.5,"A2")
arr(6.2,3.9,7.6,4.65,"D5");arr(6.2,3.2,7.6,3.15,"D6");arr(6.2,2.5,7.6,1.45,"D7")
arr(5.0,2.0,5.0,0.9)
ax.text(5,5.85,"System block / circuit diagram (Smart Greenhouse)",ha="center",fontsize=11,weight="bold")
ax.text(5,5.45,"Supply: Arduino 5 V; pump and fan powered through relays from external supply",ha="center",fontsize=8)
plt.savefig("out/fig_circuit.png",dpi=170,bbox_inches="tight");plt.close()
