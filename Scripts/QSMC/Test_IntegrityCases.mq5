#include <QSMC/QSMC_Buffer.mqh>
void Fill(QSMC_BarStamp &b,datetime t,double c){b.time=t;b.open=c;b.high=c+1;b.low=c-1;b.close=c;b.tick_volume=10;b.volume=9;b.spread=2;}
void OnStart(){CQSMCIntegrity q;bool reset;QSMC_BarStamp a[];ArrayResize(a,3);for(int i=0;i<3;i++)Fill(a[i],D'2025.01.06 10:00'+i*60,10+i);q.Observe(a,3,reset,60);q.Observe(a,3,reset,60);if(reset)Print("FAIL repeated unchanged");else Print("PASS repeated unchanged snapshot");QSMC_BarStamp b[];ArrayResize(b,4);for(int j=0;j<3;j++)b[j]=a[j];Fill(b[3],a[2].time+60,13);q.Observe(b,4,reset,60);if(reset)Print("FAIL normal new bar");else Print("PASS new closed bar incremental");b[0].close=8;q.Observe(b,4,reset,60);if(!reset)Print("FAIL old edit");else Print("PASS modified retained history reset");q.Reset();q.Observe(b,4,reset,60);QSMC_BarStamp rewind[];ArrayResize(rewind,2);rewind[0]=b[0];rewind[1]=b[1];q.Observe(rewind,2,reset,60);if(!reset)Print("FAIL rewind");else Print("PASS rewound history reset");q.Reset();ArrayResize(a,1);Fill(a[0],D'2025.01.10 16:00',1);q.Observe(a,1,reset,60);ArrayResize(a,2);Fill(a[1],D'2025.01.13 09:00',2);q.Observe(a,2,reset,60);if(reset)Print("FAIL weekend closure");else Print("PASS weekend closure accepted");q.Reset();Fill(a[0],D'2025.01.06 10:00',1);q.Observe(a,1,reset,60);Fill(a[1],D'2025.01.06 10:05',2);q.Observe(a,2,reset,60);if(!reset)Print("FAIL genuine missing intraday bars");else Print("PASS missing intraday bars detected");
// L-2 (Phase 9): non-overlap branch - grid break across the boundary detected
q.Reset();QSMC_BarStamp g[1];Fill(g[0],D'2025.01.06 10:00',1);q.Observe(g,1,reset,60);
QSMC_BarStamp g2[3];Fill(g2[0],D'2025.01.06 10:01'+30,5);Fill(g2[1],D'2025.01.06 10:02'+30,6);Fill(g2[2],D'2025.01.06 10:03'+30,7);
q.Observe(g2,3,reset,60);
if(!reset)Print("FAIL L-2 grid break undetected");else Print("PASS L-2 non-overlap grid break detected");
// L-2: grid-aligned forward slide stays silent (Rolling96 contract)
q.Reset();QSMC_BarStamp o5[5];for(int k=0;k<5;k++)Fill(o5[k],D'2025.01.06 00:00'+k*60,k);
q.Observe(o5,5,reset,60);
QSMC_BarStamp sw[120];for(int k=0;k<120;k++)Fill(sw[k],D'2025.01.06 00:00'+(105+k)*60,k);
q.Observe(sw,120,reset,60);
if(reset)Print("FAIL L-2 aligned slide false reset");else Print("PASS L-2 aligned slide silent");
// L-2: hole inside the never-before-seen window detected
q.Reset();Fill(g[0],D'2025.01.06 10:00',1);q.Observe(g,1,reset,60);
QSMC_BarStamp h4[4];Fill(h4[0],D'2025.01.06 10:01',2);Fill(h4[1],D'2025.01.06 10:02',3);Fill(h4[2],D'2025.01.06 10:12',4);Fill(h4[3],D'2025.01.06 10:13',5);
q.Observe(h4,4,reset,60);
if(!reset)Print("FAIL L-2 unseen window hole undetected");else Print("PASS L-2 unseen window hole detected");}
