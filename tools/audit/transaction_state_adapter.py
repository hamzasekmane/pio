"""Source-schema-driven logical state capture for adversarial host tests.
NOT native reflection or heap/terminal-state observability. All declared struct
fields are serialized; explicit Engine/store fields are checked separately.
"""
import re
from mql_subset_adapter import headers


def serializers(entry='Indicators/QSMC_SmcVpEngine.mq5'):
    text=headers(entry)
    text=re.sub(r'//[^\n]*|/\*[\s\S]*?\*/','',text)
    structs={'MqlRates': ['time','open','high','low','close','tick_volume','real_volume','spread']}
    for name, body in re.findall(r'struct\s+(\w+)\s*\{([^{}]*)\};',text):
        fields=[]
        for decl in body.split(';'):
            if not decl.strip():continue
            typ, names=decl.strip().split(None,1)
            for field in names.split(','):
                field=field.strip()
                assert re.fullmatch(r'\w+(\[\w*\])?',field),(name,decl)
                fields.append(field.split('[')[0])
        structs[name]=fields
    code=''.join(f'void Pack(std::ostringstream &s,const {name} &v);\n' for name in structs)
    code+=r'''
template<class T> void Pack(std::ostringstream &s,const T &v){s<<v<<";";}
void Pack(std::ostringstream &s,const string &v){s<<v.size()<<":"<<v<<";";}
template<class T> void Pack(std::ostringstream &s,const std::vector<T> &v){s<<v.size()<<"[";for(const auto &x:v)Pack(s,x);s<<"]";}
'''
    for name,fields in structs.items():
        code+=f'void Pack(std::ostringstream &s,const {name} &v){{'
        code+=''.join(f'Pack(s,v.{f});' for f in fields)+'}\n'
    return code

ENGINE_FIELDS='m_last_processed m_evaluation_failed m_bias m_zone_bias m_liq_bias m_last_high m_last_low m_prior_high m_prior_low m_pdh m_pdl m_high_event m_low_event m_prev_high_sw m_prev_low_sw m_high_class m_low_class m_last_structure_event m_last_structure_time'.split()
ENGINE_SIGNATURE='string EngineSig(CQSMCEngine &e){std::ostringstream s;s<<std::setprecision(17);'
ENGINE_SIGNATURE+=''.join(f'Pack(s,e.{f});' for f in ENGINE_FIELDS)
for store, array, clock in [('m_signals','s',''),('m_zones','z','Pack(s,e.m_zones.last_decay_time);'),('m_liquidity','a','')]:
    ENGINE_SIGNATURE+=f'Pack(s,ArraySize(e.{store}.{array}));Pack(s,e.{store}.count);Pack(s,e.{store}.seq);Pack(s,e.{store}.last_evaluation_time);'+clock
    ENGINE_SIGNATURE+=f'for(int i=0;i<e.{store}.count;i++)Pack(s,e.{store}.{array}[i]);'
ENGINE_SIGNATURE+='return s.str();}\n'

SHELL_SIGNATURE=r'''
string Committed(){std::ostringstream s;s<<std::setprecision(17);Pack(s,EngineSig(Engine));
Pack(s,Integrity.m_capacity);Pack(s,Integrity.m_count);Pack(s,Integrity.m_last_time);Pack(s,Integrity.m_ready);Pack(s,ArraySize(Integrity.m_tail));
for(int i=0;i<Integrity.m_count;i++)Pack(s,Integrity.m_tail[i]);
Pack(s,LatestMTF);Pack(s,LatestV170);Pack(s,g_last_dash_output);Pack(s,g_last_closed_time);Pack(s,g_context_retry);Pack(s,g_context_retry_at);
Pack(s,NoPeerRates);Pack(s,PeerRates);Pack(s,Dummy);Pack(s,ChartObjects.prefix);Pack(s,mock_comment);Pack(s,mock_alerts);Pack(s,mock_audit_prints);
for(auto &x:mock_objects){Pack(s,x.first);Pack(s,x.second);}return s.str();}
'''
