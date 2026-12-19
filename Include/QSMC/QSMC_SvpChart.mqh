#ifndef QSMC_SVPCHART_MQH
#define QSMC_SVPCHART_MQH
class CQSMCChart {private:string prefix;public:CQSMCChart(){prefix="QSMC170_";}void SetPrefix(string p){prefix=p;}bool DrawZone(ulong id,datetime t1,double p1,datetime t2,double p2,color c){string name=prefix+"Z_"+(string)id;if(ObjectFind(0,name)<0){if(!ObjectCreate(0,name,OBJ_RECTANGLE,0,t1,p1,t2,p2))return false;}else{ObjectMove(0,name,0,t1,p1);ObjectMove(0,name,1,t2,p2);}ObjectSetInteger(0,name,OBJPROP_COLOR,c);ObjectSetInteger(0,name,OBJPROP_BACK,true);return true;}
// M-1b: liquidity level / PDH-PDL marker (two-point trend line, no ray).
bool DrawLevel(const string tag,datetime t1,double p1,datetime t2,double p2,color c){string name=prefix+"L_"+tag;if(ObjectFind(0,name)<0){if(!ObjectCreate(0,name,OBJ_TREND,0,t1,p1,t2,p2))return false;}else{ObjectMove(0,name,0,t1,p1);ObjectMove(0,name,1,t2,p2);}ObjectSetInteger(0,name,OBJPROP_COLOR,c);ObjectSetInteger(0,name,OBJPROP_RAY_RIGHT,false);ObjectSetInteger(0,name,OBJPROP_BACK,true);return true;}
void Clear(){ObjectsDeleteAll(0,prefix);}};
#endif
