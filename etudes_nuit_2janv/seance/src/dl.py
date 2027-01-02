import subprocess,re,os,time,sys,zipfile
D="/tmp/nuit/agents/seance/hist/"
def hd(pair,y,m=None):
    f=f"{D}{pair}_{y}{'' if m is None else f'_{m:02d}'}.zip"
    if os.path.exists(f) and os.path.getsize(f)>5000: return True
    u=f"https://www.histdata.com/download-free-forex-historical-data/?/ascii/1-minute-bar-quotes/{pair.lower()}/{y}"+("" if m is None else f"/{m}")
    p=subprocess.run(["curl","-sL","-m","60","-A","Mozilla/5.0",u],capture_output=True,text=True,errors="ignore").stdout
    k=re.search(r'id="tk" value="([0-9a-f]+)"',p)
    if not k: print("pas de formulaire",pair,y,m,flush=True); return False
    dm=f"{y}" if m is None else f"{y}{m:02d}"
    subprocess.run(["curl","-sL","-m","120","-A","Mozilla/5.0","-e",u,"-o",f,"--data",f"tk={k[1]}&date={y}&datemonth={dm}&platform=ASCII&timeframe=M1&fxpair={pair}","https://www.histdata.com/get.php"])
    s=os.path.getsize(f) if os.path.exists(f) else 0
    print(pair,y,m,s,flush=True); time.sleep(2)
    return s>5000
if __name__=="__main__":
    for pair in sys.argv[1].split(","):
        for y in range(2010,2024): hd(pair,y)
