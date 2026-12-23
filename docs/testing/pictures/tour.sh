# tour.sh PREFIX EXE : the weak views, always the same
S=docs/testing/saves/twenty-years-busy.lwr; p=$1
SCALE=1 SIZE=1920x1080 timeout 580 $2 load:$S settle key:H sky:10,0 cam:0,0,40,30,900 wait:40 shot:${p}1 cam:700,700,100,8,300 wait:30 shot:${p}2 cam:-2000,300,270,20,160 wait:30 shot:${p}3 cam:-1400,-900,310,18,120 wait:30 shot:${p}4 \
 cam:0,1500,0,20,140 wait:30 shot:${p}5 cam:-900,600,135,18,110 wait:30 shot:${p}6 cam:900,300,45,18,110 wait:30 shot:${p}7 cam:500,-400,300,15,90 wait:30 shot:${p}8 sky:18,0 cam:-900,600,135,14,200 wait:40 shot:${p}9 cam:0,0,40,30,900 wait:30 shot:${p}10 sky:22,0 wait:40 shot:${p}11 cam:2000,0,90,20,160 sky:10,0 wait:40 shot:${p}12 2>&1 | grep triang | sed 's/.*play.//'
python .agents/sheet.py ${p^^} ${p}{1,2,3,4,5,6,7,8,9,10,11,12}
