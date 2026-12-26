"""StudyPilot — native Streamlit workspace for the existing six-tool agent.
Actual schedule writes still pass through AgentSession.resolve after approval.
"""
from __future__ import annotations
import html
import json
from datetime import date
import pandas as pd
import streamlit as st
import agent
from demo_llm import DemoClient

st.set_page_config(page_title='StudyPilot | Weekly study command center',page_icon='🎓',layout='wide',initial_sidebar_state='auto')
CSS='''<style>
.stApp{background:#f3f6f9;color:#1e2c42}.block-container{max-width:1220px;padding-top:4rem;padding-bottom:3rem}.stApp [data-testid="stHeader"]{background:#f3f6f9b8}#MainMenu,footer{visibility:hidden}section[data-testid="stSidebar"]{background:#e8edf5;border-right:1px solid #dae2ee}section[data-testid="stSidebar"] p,section[data-testid="stSidebar"] label{color:#283b56}.brand{font-size:1.43rem;color:#14233c;font-weight:850;letter-spacing:-.045em}.brand span{color:#3659b5}.hero{background:#14233c;border-radius:22px;color:#e9f0ff;display:grid;grid-template-columns:minmax(0,1fr) minmax(170px,250px);align-items:center;gap:22px;padding:clamp(22px,4vw,34px);margin-bottom:19px;overflow:hidden}.hero .eyebrow{color:#a0b6e8;text-transform:uppercase;font-weight:700;letter-spacing:.14em;font-size:11px}.hero h1{color:#fff;font-size:clamp(1.8rem,4vw,2.8rem);font-weight:850;line-height:1.04;margin:9px 0 12px;letter-spacing:-.055em}.hero p{color:#bed0ed;line-height:1.55;margin:0;max-width:680px}.tag{display:inline-block;font-size:11px;font-weight:700;background:#253957;border:1px solid #385075;padding:5px 10px;margin:12px 6px 0 0;border-radius:30px;color:#dbe8ff}.heroart{border:1px solid #435674;background:#1a2b46;padding:16px;border-radius:13px;color:#e5eeff;transform:rotate(-3deg);box-shadow:9px 9px #0d1a30}.heroart strong{font-size:12px;letter-spacing:.09em;display:block;margin-bottom:12px}.heroart .weekline{display:grid;grid-template-columns:repeat(7,1fr);gap:4px}.heroart .weekline i{background:#3d5278;border-radius:5px;height:26px}.heroart .weekline i:nth-child(2n){background:#5c7dd0}.heroart .weekline i:nth-child(5){background:#78c7b1}.heroart div:last-child{color:#a8bfdd;font-size:12px;margin-top:12px}.metric{background:#fff;border:1px solid #dce4ef;border-radius:15px;padding:14px 16px;min-height:104px;color:#1d2c43}.metric .lbl{font-size:10px;font-weight:800;letter-spacing:.11em;color:#687b96;text-transform:uppercase}.metric .val{display:block;font-size:1.9rem;line-height:1.12;font-weight:850;margin-top:7px;overflow-wrap:anywhere}.metric .sub{color:#657894;font-size:.78rem;margin-top:4px}.metric.green{border-left:4px solid #3c9b83}.metric.blue{border-left:4px solid #4c6ed0}.metric.amber{border-left:4px solid #d49739}.metric.red{border-left:4px solid #c96767}.welcome{background:#fff;border:1px solid #dce4ef;padding:20px;border-radius:16px;margin-bottom:12px;color:#20344e}.welcome h3{margin:0 0 5px;color:#20344e}.welcome p{margin:0;color:#586d85}.stButton>button,.stDownloadButton>button{border-radius:10px;font-weight:700}.stButton>button[kind="primary"]{background:#3659b5;color:white;border-color:#3659b5}.stButton>button[kind="primary"] p,.stButton>button[kind="primary"] span{color:white!important}.stTabs [data-baseweb="tab"]{font-weight:700}.stTabs [aria-selected="true"]{color:#3659b5!important}[data-testid="stChatMessage"]{background:#fff;border:1px solid #dbe3ef;border-radius:14px;padding:11px 14px;margin-bottom:7px}.safe-note{background:#dceee6;border:1px solid #bad9c9;padding:11px;border-radius:11px;color:#245b4c;font-size:.84rem;line-height:1.5}.approval{background:#fff6e4;border:1.5px solid #e2b554;border-radius:16px;padding:17px;color:#66430d;margin-bottom:8px}.approval .title{font-size:1.05rem;font-weight:850}.approval .instruction{font-size:.83rem;color:#775a2e;line-height:1.5}.approval .detail{background:#fff;border:1px solid #ead0a0;color:#29384a;border-radius:9px;margin:10px 0;padding:10px;overflow-wrap:anywhere}.trace{border-left:2px solid #d4deef;margin:8px 0 4px 8px;padding-left:12px;color:#344761}.trace-row{display:grid;grid-template-columns:90px minmax(0,1fr);gap:8px;margin:6px 0;align-items:start;font-size:.85rem}.trace-row .chip{font-size:10px;letter-spacing:.04em;font-weight:850;color:#294b98;background:#e6eefc;padding:5px;text-align:center;border-radius:6px}.trace-row .chip.warn{color:#775214;background:#fff0d4}.trace-row .chip.good{background:#dcf1e6;color:#24614c}.trace-row .chip.bad{background:#f9e1e1;color:#962f2f}.trace-row .text{overflow-wrap:anywhere;white-space:pre-wrap}.week{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:7px}.day{background:#fff;border:1px solid #dce4ef;border-radius:13px;padding:12px 9px;min-width:0;min-height:190px;color:#21334d}.day.today{border:2px solid #4c6ed0}.day.weekend{background:#f6f9ff}.day .name{font-weight:850;display:flex;justify-content:space-between;gap:4px}.day .name small{color:#3659b5;font-size:9px;letter-spacing:.07em}.day .notes{font-size:.74rem;color:#6d809a;margin:8px 0;min-height:35px;overflow-wrap:anywhere}.bar{height:7px;background:#edf1f8;display:flex;border-radius:99px;overflow:hidden;margin-bottom:9px}.bar i{display:block;height:100%}.bar .cls{background:#b3c2dd}.bar .study{background:#4c6ed0}.session{background:#e7eefc;color:#2d4e9e;padding:7px;border-radius:7px;margin:5px 0;font-size:.8rem;font-weight:700;overflow-wrap:anywhere}.session small{display:block;font-weight:500}.free{font-size:.78rem;color:#286853;margin-top:8px;font-weight:750}.empty{font-size:.77rem;color:#7387a0;min-height:45px}.datahint{background:#edf3fc;color:#31486a;border:1px solid #d1dff4;border-radius:10px;padding:11px;margin-bottom:12px;font-size:.85rem}.flow{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px}.flow>div{background:white;border:1px solid #dce4ef;border-radius:13px;padding:15px;color:#243752}.flow strong{display:block;color:#3659b5;margin-bottom:6px}.flow p{font-size:.86rem;margin:0}.footer-note{font-size:.78rem;color:#637795}@media(max-width:950px){.week{grid-template-columns:repeat(4,minmax(0,1fr))}}@media(max-width:600px){.hero{grid-template-columns:1fr;padding:22px}.heroart{display:none}.week{grid-template-columns:repeat(2,minmax(0,1fr))}.flow{grid-template-columns:1fr}.trace-row{grid-template-columns:72px minmax(0,1fr)}.metric .val{font-size:1.5rem}.block-container{padding-top:3.5rem}}
</style>'''
st.markdown(CSS,unsafe_allow_html=True)
ss=st.session_state
for key,value in [('schedule',[]),('messages',[]),('session',None),('stats',{'approved':0,'denied':0}),('queued',None),('reset_confirm',False)]:ss.setdefault(key,value)
EXAMPLES=[('🗓️ Plan my week','Plan my week from my deadlines.'),('📘 Book Python','Look up Python and schedule a session on Monday.'),('⚠️ Long weekend session','Book a 5 hour Physics session on Saturday.'),('🗑️ Cancel a topic','Cancel my Calculus sessions.')]

def esc(x):return html.escape(str(x),quote=True)
def key_from_secrets():
    try:return st.secrets.get('GEMINI_API_KEY') or st.secrets.get('GOOGLE_API_KEY')
    except Exception:return None

with st.sidebar:
    st.markdown('<div class="brand">Study<span>Pilot</span></div>',unsafe_allow_html=True);st.caption('Weekly study command center');st.divider()
    configured=key_from_secrets() or agent.load_api_key()
    brain=st.radio('Agent mode',['Gemini (live)','Offline demo'],index=0 if configured else 1,disabled=ss.session is not None,help='Offline demo uses scripted rules, not a live AI model.')
    api_key=configured
    if brain=='Gemini (live)':
        if configured:st.success('Gemini key configured')
        else:api_key=st.text_input('Gemini API key',type='password',placeholder='Session only').strip()
    else:st.info('Offline demo: deterministic scripted agent, no API key or network.')
    data_choice=st.selectbox('Data source',['Repository CSV (as recorded)','Rolling sample dates (demo)'],index=0 if brain=='Gemini (live)' else 1,disabled=ss.session is not None or bool(ss.schedule),help='Rolling sample deadlines are illustrative dates relative to today. Original CSVs remain unchanged.')
    data_mode='demo' if data_choice.startswith('Rolling') else 'repository'
    if data_mode=='demo':st.caption('Illustrative rolling deadlines. Timetable and topic records use the checked-in sample files.')
    st.divider();st.markdown('**Quick requests**')
    for label,text in EXAMPLES:
        if st.button(label,key=f'ex_{label}',width='stretch',disabled=ss.session is not None):ss.queued=text
    st.markdown('<div class="safe-note">Read tools run automatically. Every schedule change, including cancellations, waits for your explicit approval.</div>',unsafe_allow_html=True)
    st.divider()
    if st.button('Clear conversation',disabled=ss.session is not None,width='stretch'):ss.messages=[];st.rerun()
    if st.button('Reset weekly plan',disabled=ss.session is not None or not ss.schedule,width='stretch'):ss.reset_confirm=True
    if ss.reset_confirm and ss.session is None:
        st.warning('Remove all sessions from this private weekly plan?')
        c1,c2=st.columns(2)
        if c1.button('Confirm reset',type='primary'):ss.schedule.clear();ss.stats={'approved':0,'denied':0};ss.reset_confirm=False;st.rerun()
        if c2.button('Keep plan'):ss.reset_confirm=False;st.rerun()


def finish_turn():
    sess=ss.session
    if sess is not None and sess.done:
        ss.messages.append({'role':'assistant','events':sess.events,'content':sess.final or 'The agent reached its step limit or could not finish. Try a smaller request.','mode':getattr(sess,'display_mode','')});ss.session=None


def advance():
    try:ss.session.advance()
    except Exception:
        sess=ss.session
        ss.messages.append({'role':'assistant','events':sess.events,'content':'The agent could not continue. Check the model configuration and connection, or try Offline demo. Only actions you explicitly approved may have changed your plan.','mode':getattr(sess,'display_mode','')});ss.session=None
        return
    finish_turn()


def start_turn(prompt):
    prompt=prompt.strip()[:1000]
    if not prompt:return
    ss.messages.append({'role':'user','content':prompt})
    if brain=='Gemini (live)' and not api_key:
        ss.messages.append({'role':'assistant','events':[],'content':'Gemini is not configured. Add a key in settings or select Offline demo.','mode':brain});return
    try:client=DemoClient(data_mode) if brain=='Offline demo' else agent.make_client(api_key)
    except (Exception,SystemExit):
        ss.messages.append({'role':'assistant','events':[],'content':'Could not initialize the selected agent. Check your key or use Offline demo.','mode':brain});return
    ss.session=agent.AgentSession(client,schedule=ss.schedule,data_mode=data_mode).start(prompt);ss.session.display_mode=brain
    with st.spinner('Running the planning tools…'):advance()


def decide(approved):
    if ss.session is None or ss.session.pending is None:return
    ss.stats['approved' if approved else 'denied']+=1
    ss.session.resolve(bool(approved))
    with st.spinner('Continuing after your decision…'):advance()


def trace_html(events):
    rows=[]
    for event in events:
        kind=event['kind'];step=event.get('step',0)
        if kind in ('user','think'):continue # present observable actions/observations, not hidden reasoning
        tone='';label=f'STEP {step}';text=''
        if kind=='act':text=f"{event.get('tool')}({json.dumps(event.get('params',{}),ensure_ascii=False)})"
        elif kind=='observe':tone='good' if event.get('status')=='ok' else 'bad';label='RESULT';text=event.get('text','')
        elif kind=='approval_request':tone='warn';label='APPROVAL';text=event.get('text','')
        elif kind=='approval_result':tone='good' if event.get('approved') else 'bad';label='APPROVED' if event.get('approved') else 'DENIED';text='Your explicit decision was applied.'
        elif kind=='final':tone='good';label='COMPLETE';text='Agent returned its final response.'
        else:tone='bad';label='NOTE';text=event.get('text','')
        rows.append(f'<div class="trace-row"><span class="chip {tone}">{esc(label)}</span><span class="text">{esc(text)}</span></div>')
    return '<div class="trace">'+''.join(rows)+'</div>'


def render_message(msg):
    with st.chat_message(msg['role'],avatar='🧑‍🎓' if msg['role']=='user' else '🎓'):
        st.markdown(msg['content']);
        if msg.get('mode'):st.caption(msg['mode']+' · '+('scripted workflow' if msg['mode']=='Offline demo' else 'Gemini assisted'))
        if msg.get('events'):
            with st.expander('View tool activity and approval events'):st.markdown(trace_html(msg['events']),unsafe_allow_html=True)


def approval_card(p):
    params=p['params'];tool=p['tool']
    if tool=='schedule_session':
        day=agent.normalize_day(params.get('day','today'));what=f'Book <b>{esc(params.get("duration_hours"))} hours</b> of <b>{esc(params.get("topic"))}</b> on <b>{esc(day)}</b>.'
        if str(params.get('day','')).strip()!=day:what+=f' Requested day: {esc(params.get("day","today"))}.'
    else:
        topic=str(params.get('topic','')).strip();matches=[s for s in ss.schedule if topic and topic.lower() in s['topic'].lower()];what=f'Cancel <b>{len(matches)} matching session(s)</b> for <b>{esc(topic or "invalid blank topic")}</b>.'
        for s in matches:what+=f'<br>{esc(s["day"])} · {esc(s["topic"])} · {esc(s["hours"])} h'
    st.markdown(f'<div class="approval"><div class="title">Your approval is required</div><div class="detail">{what}</div><div class="instruction">{esc(p["reason"])}. No change is applied until you approve. The application rechecks valid input and daily capacity.</div></div>',unsafe_allow_html=True)
    b1,b2=st.columns(2);b1.button('Approve change',key='approve_btn',type='primary',width='stretch',on_click=decide,args=(True,));b2.button('Deny change',key='deny_btn',width='stretch',on_click=decide,args=(False,))


if ss.queued and ss.session is None:
    prompt,ss.queued=ss.queued,None;ss.reset_confirm=False;start_turn(prompt)

st.markdown('''<div class="hero"><div><div class="eyebrow">STUDYPILOT / ACADEMIC OPERATIONS</div><h1>Make room for<br>what matters.</h1><p>Turn workload and deadlines into a manageable weekly study plan. The planning agent reads your timetable, suggests actions, and waits for you before every change.</p><span class="tag">6 custom tools</span><span class="tag">Human approval</span><span class="tag">Private local plan</span></div><div class="heroart"><strong>YOUR STUDY WEEK</strong><div class="weekline"><i></i><i></i><i></i><i></i><i></i><i></i><i></i></div><div>Plan · review · approve</div></div></div>''',unsafe_allow_html=True)
cols=st.columns(4)
for c,l,v,sub,tone in zip(cols,['Booked sessions','Study hours','Approved','Denied'],[len(ss.schedule),f'{sum(x["hours"] for x in ss.schedule):g}',ss.stats['approved'],ss.stats['denied']],['This weekly plan','Hours reserved','Decisions you allowed','Decisions you declined'],['blue','blue','green','amber']):c.markdown(f'<div class="metric {tone}"><div class="lbl">{esc(l)}</div><span class="val">{esc(v)}</span><div class="sub">{esc(sub)}</div></div>',unsafe_allow_html=True)
st.caption(('Offline scripted demo' if brain=='Offline demo' else 'Gemini assist')+' · '+('Rolling synthetic deadlines' if data_mode=='demo' else 'Repository source dates')+' · No external calendar integration')
chat,planner,data,how=st.tabs(['Assistant','Weekly planner','Source data','How it works'])
with chat:
    if not ss.messages and ss.session is None:
        st.markdown('<div class="welcome"><h3>What do you need to study?</h3><p>Try a quick request or ask for your own plan. Review the exact action before approving it.</p></div>',unsafe_allow_html=True)
        for i in range(0,len(EXAMPLES),2):
            for col,(label,text) in zip(st.columns(2),EXAMPLES[i:i+2]):
                if col.button(label,key=f'start_{label}',width='stretch'):ss.queued=text;st.rerun()
    for msg in ss.messages:render_message(msg)
    if ss.session is not None:
        with st.chat_message('assistant',avatar='🎓'):
            st.markdown('**Waiting for your decision**' if ss.session.pending else '**Planning…**');st.markdown(trace_html(ss.session.events),unsafe_allow_html=True)
            if ss.session.pending:approval_card(ss.session.pending)
    typed=st.chat_input('e.g. Book 2 hours of Python on Friday',disabled=ss.session is not None,max_chars=1000)
    if typed:ss.reset_confirm=False;start_turn(typed);st.rerun()
with planner:
    st.subheader('Your weekly plan');st.caption('Entries are weekday-based, not date-specific events. Busy hours come from your selected source timetable.')
    baseline={r['day']:r for r in agent._read_csv('timetable.csv',data_mode)};today=agent.normalize_day('today');parts=[]
    for day in [d.title() for d in agent.WEEKDAYS]:
        busy=agent._busy_hours(day,data_mode);booked=[s for s in ss.schedule if s['day']==day];study=sum(x['hours'] for x in booked);free=max(0,agent.MAX_HOURS_PER_DAY-busy-study)
        meta=baseline.get(day,{}).get('note','Timetable unavailable');tag='<small>TODAY</small>' if day==today else ''
        sess=''.join(f'<div class="session">{esc(s["topic"])}<small>{s["hours"]:g} h</small></div>' for s in booked) or '<div class="empty">Nothing planned</div>'
        classes='day'+(' today' if day==today else '')+(' weekend' if day in ('Saturday','Sunday') else '')
        parts.append(f'<div class="{classes}"><div class="name">{day[:3]}{tag}</div><div class="notes">{busy:g} h busy<br>{esc(meta)}</div><div class="bar"><i class="cls" style="width:{min(100,busy/8*100):.1f}%"></i><i class="study" style="width:{min(100,study/8*100):.1f}%"></i></div>{sess}<div class="free">{free:g} h free</div></div>')
    st.markdown('<div class="week">'+''.join(parts)+'</div>',unsafe_allow_html=True);st.caption('Grey: timetable commitments · Blue: approved study sessions')
    if ss.schedule:
        df=pd.DataFrame(ss.schedule).rename(columns={'day':'Day','topic':'Topic','hours':'Hours'});st.dataframe(df,hide_index=True,width='stretch')
        safe=df.copy();safe['Topic']=safe['Topic'].map(lambda x:"'"+x if x[:1] in '=+-@' else x)
        st.download_button('Download weekly plan (CSV)',safe.to_csv(index=False),'weekly_plan.csv','text/csv',width='stretch')
    else:st.info('No sessions booked yet. Propose a session in Assistant and approve it to begin.')
with data:
    st.subheader('The selected source records')
    if data_mode=='demo':st.markdown('<div class="datahint">Illustrative rolling sample deadlines relative to today, clearly separate from original CSV dates. Timetable and topic examples remain the checked-in source.</div>',unsafe_allow_html=True)
    else:st.markdown('<div class="datahint">The original repository CSV dates are displayed exactly as recorded. Past entries are marked overdue and do not become upcoming deadlines automatically.</div>',unsafe_allow_html=True)
    dl=pd.DataFrame(agent._read_csv('deadlines.csv',data_mode))
    if not dl.empty and 'due' in dl:
        dates=pd.to_datetime(dl['due'],errors='coerce');dl['Days left']=(dates-pd.Timestamp(date.today())).dt.days;dl['Status']=dl['Days left'].map(lambda v:'Unknown date' if pd.isna(v) else ('Overdue' if v<0 else 'Due today' if v==0 else 'Upcoming'))
        st.dataframe(dl,hide_index=True,width='stretch')
    else:st.warning('Deadline source is missing or empty.')
    a,b=st.columns(2)
    with a:st.markdown('**Timetable commitments**');st.dataframe(pd.DataFrame(agent._read_csv('timetable.csv',data_mode)),hide_index=True,width='stretch')
    with b:st.markdown('**Topic information**');st.dataframe(pd.DataFrame(agent._read_csv('topics.csv',data_mode)),hide_index=True,width='stretch')
with how:
    st.subheader('A bounded planning loop')
    st.markdown('<div class="flow"><div><strong>01 · Read</strong><p>Read CSV deadlines, topic information and free hours.</p></div><div><strong>02 · Propose</strong><p>Read-only tools run immediately; every write waits for the human.</p></div><div><strong>03 · Observe</strong><p>Application executes approved changes and returns the result. The loop stops after at most 12 steps.</p></div></div>',unsafe_allow_html=True)
    st.dataframe(pd.DataFrame([('read_deadlines','Deadlines','Automatic read'),('get_topic_info','Topic guide','Automatic read'),('check_free_time','Daily capacity','Automatic read'),('view_schedule','Booked sessions','Automatic read'),('schedule_session','Add session','Approval required'),('cancel_session','Cancel matching sessions','Approval required')],columns=['Tool','Purpose','Approval policy']),hide_index=True,width='stretch')
    st.markdown('**Safety & boundaries**\n\n- The weekly plan is isolated to your browser session and resets on restart.\n- Each booking or cancellation requires a separate explicit decision; invalid hours and unavailable days are rejected in application code.\n- Offline demo is scripted; live Gemini requires a key. No real external calendar is connected.\n- Review tool results instead of relying on model claims about what was completed.')
