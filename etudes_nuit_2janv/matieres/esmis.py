import re,subprocess,sys,json,time
slug,out=sys.argv[1:3]; rows={}
p=0
while True:
    h=subprocess.run(["curl","-sL","-m","60",f"https://esmis.nal.usda.gov/publication/{slug}?page={p}"],capture_output=True,text=True,errors="replace").stdout
    n=0
    for tr in re.findall(r"<tr>.*?</tr>",h,flags=re.S):
        d=re.search(r'datetime="(\d{4}-\d\d-\d\d)',tr)
        if d:
            l=re.findall(r'href="([^"]+\.(?:txt|TXT|xls|xml|csv|zip|pdf))"',tr); rows.setdefault(d[1],[]); rows[d[1]]=sorted(set(rows[d[1]]+l)); n+=1
    print(p,n,len(rows)); 
    last=max([int(x) for x in re.findall(r'\?page=(\d+)',h)]+[0]); 
    if not n or p>=last: break
    p+=1; time.sleep(.3)
json.dump(rows,open(out,"w"),indent=0)
k=sorted(rows); print(slug,len(k),k[0],k[-1],rows[k[0]],rows[k[len(k)//2]])
