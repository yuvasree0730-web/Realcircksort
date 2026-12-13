import io, json, zipfile, requests, time
from collections import defaultdict
from datetime import datetime
import pandas as pd
import streamlit as st
from algorithms import sort_records

st.set_page_config(page_title="CricRank | Real Cricket Analytics", page_icon="🏏", layout="wide")
st.title("🏏 CricRank")
st.caption("Cricket Player Statistics Sorting & Analysis • Men's and Women's Cricket")

SOURCES = {
    "IPL (Men)": ["https://cricsheet.org/downloads/ipl_male_json.zip"],
    "WPL (Women)": ["https://cricsheet.org/downloads/wpl_female_json.zip"],
    "Test (Men)": ["https://cricsheet.org/downloads/tests_male_json.zip"],
    "Test (Women)": ["https://cricsheet.org/downloads/tests_female_json.zip"],
    "ODI (Men)": ["https://cricsheet.org/downloads/odis_male_json.zip"],
    "ODI (Women)": ["https://cricsheet.org/downloads/odis_female_json.zip"],
    "T20I (Men)": ["https://cricsheet.org/downloads/t20s_male_json.zip"],
    "T20I (Women)": ["https://cricsheet.org/downloads/t20s_female_json.zip"],
    "Men's ODI World Cup": ["https://cricsheet.org/downloads/icc_mens_cricket_world_cup_male_json.zip"],
    "Men's T20 World Cup": ["https://cricsheet.org/downloads/icc_mens_t20_world_cup_male_json.zip"],
    "Women's ODI World Cup": ["https://cricsheet.org/downloads/icc_womens_cricket_world_cup_female_json.zip"],
    "Women's T20 World Cup": ["https://cricsheet.org/downloads/icc_womens_t20_world_cup_female_json.zip"],
}

METRICS = [
    "Matches", "Runs", "Dismissals", "Batting Average", "Strike Rate",
    "Centuries", "Half-centuries", "Fours", "Sixes", "Highest Score",
    "Wickets", "Runs Conceded", "Bowling Average", "Economy", "Bowling Strike Rate",
    "Five-wicket Hauls", "Catches", "Run Outs", "Stumpings"
]
BAT = ["Runs", "Batting Average", "Strike Rate", "Centuries", "Half-centuries", "Fours", "Sixes", "Highest Score"]
BOWL = ["Wickets", "Bowling Average", "Economy", "Bowling Strike Rate", "Runs Conceded", "Five-wicket Hauls"]
FIELD = ["Catches", "Run Outs", "Stumpings"]

def _safe_div(a,b):
    return round(a/b,2) if b else None

def parse_match(obj, source_label):
    info = obj.get("info", {})
    gender = str(info.get("gender", "unknown")).title()
    match_type = info.get("match_type", "Unknown")
    teams = info.get("teams", [])
    event = info.get("event") or {}
    comp = event.get("name") or source_label
    season = str(event.get("season") or (info.get("dates") or ["Unknown"])[0][:4])
    date = (info.get("dates") or [""])[0]
    participants = {}
    for team, names in (info.get("players") or {}).items():
        for name in names:
            participants[name] = team
    p = defaultdict(lambda: {
        "Runs":0, "Balls Faced":0, "Dismissals":0, "Centuries":0, "Half-centuries":0,
        "Fours":0, "Sixes":0, "Highest Score":0, "Wickets":0, "Runs Conceded":0,
        "Legal Balls Bowled":0, "Five-wicket Hauls":0, "Catches":0, "Run Outs":0, "Stumpings":0
    })
    for innings in obj.get("innings", []):
        innings_runs = defaultdict(int)
        innings_wickets = defaultdict(int)
        for over in innings.get("overs", []):
            for delivery in over.get("deliveries", []):
                batter = delivery.get("batter")
                bowler = delivery.get("bowler")
                non_striker = delivery.get("non_striker")
                runs = delivery.get("runs", {})
                batter_runs = int(runs.get("batter", 0))
                extras = delivery.get("extras", {}) or {}
                total = int(runs.get("total", batter_runs))
                wides = int(extras.get("wides", 0))
                noballs = int(extras.get("noballs", 0))
                if batter:
                    p[batter]["Runs"] += batter_runs
                    innings_runs[batter] += batter_runs
                    if not wides:
                        p[batter]["Balls Faced"] += 1
                    if batter_runs == 4: p[batter]["Fours"] += 1
                    if batter_runs == 6: p[batter]["Sixes"] += 1
                if bowler:
                    p[bowler]["Runs Conceded"] += batter_runs + wides + noballs
                    if wides == 0 and noballs == 0:
                        p[bowler]["Legal Balls Bowled"] += 1
                for wicket in delivery.get("wickets", []) or []:
                    kind = wicket.get("kind", "").lower()
                    out_player = wicket.get("player_out")
                    if out_player:
                        if kind not in ("retired hurt", "obstructing the field"):
                            p[out_player]["Dismissals"] += 1
                        credited = kind in ("bowled","caught","caught and bowled","lbw","stumped","hit wicket","hit the ball twice")
                        if bowler and credited:
                            p[bowler]["Wickets"] += 1
                            innings_wickets[bowler] += 1
                        for f in wicket.get("fielders", []) or []:
                            fname = f.get("name") if isinstance(f,dict) else f
                            if fname:
                                if kind in ("caught","caught and bowled"): p[fname]["Catches"] += 1
                                elif kind == "run out": p[fname]["Run Outs"] += 1
                                elif kind == "stumped": p[fname]["Stumpings"] += 1
        for name, score in innings_runs.items():
            p[name]["Highest Score"] = max(p[name]["Highest Score"], score)
            if score >= 100: p[name]["Centuries"] += 1
            elif score >= 50: p[name]["Half-centuries"] += 1
        for name, count in innings_wickets.items():
            if name and count >= 5: p[name]["Five-wicket Hauls"] += 1
    rows=[]
    for name, vals in p.items():
        team=participants.get(name, "Unknown")
        matches=1
        balls=vals["Balls Faced"]
        legal=vals["Legal Balls Bowled"]
        rows.append({
            "Gender":gender, "Format":match_type, "Competition":comp, "Season":season,
            "Player":name, "Team":team, "Matches":matches,
            "Runs":vals["Runs"], "Dismissals":vals["Dismissals"], "Balls Faced":vals["Balls Faced"],
            "Batting Average":_safe_div(vals["Runs"], vals["Dismissals"]),
            "Strike Rate":_safe_div(vals["Runs"]*100, balls),
            "Centuries":vals["Centuries"], "Half-centuries":vals["Half-centuries"],
            "Fours":vals["Fours"], "Sixes":vals["Sixes"], "Highest Score":vals["Highest Score"],
            "Wickets":vals["Wickets"], "Runs Conceded":vals["Runs Conceded"], "Legal Balls Bowled":vals["Legal Balls Bowled"],
            "Bowling Average":_safe_div(vals["Runs Conceded"], vals["Wickets"]),
            "Economy":_safe_div(vals["Runs Conceded"]*6, legal),
            "Bowling Strike Rate":_safe_div(legal, vals["Wickets"]),
            "Five-wicket Hauls":vals["Five-wicket Hauls"],
            "Catches":vals["Catches"], "Run Outs":vals["Run Outs"], "Stumpings":vals["Stumpings"],
            "Source": "Cricsheet ball-by-ball data", "Match Date":date
        })
    return rows

@st.cache_data(show_spinner=False, ttl=86400, max_entries=12)
def load_real_stats(source_names):
    all_rows=[]
    match_count=0
    for source_name in source_names:
        urls=SOURCES[source_name]
        for url in urls:
            response=requests.get(url, timeout=180, headers={"User-Agent":"CricRank academic project"})
            response.raise_for_status()
            zf=zipfile.ZipFile(io.BytesIO(response.content))
            for fname in zf.namelist():
                if not fname.lower().endswith(".json"): continue
                try:
                    obj=json.loads(zf.read(fname))
                    info=obj.get("info",{})
                    # Guard against mixed-gender / wrong-format files in broad packs.
                    if source_name.endswith("(Men)") and info.get("gender")=="female": continue
                    if source_name.endswith("(Women)") and info.get("gender")=="male": continue
                    if "World Cup" in source_name and "world cup" not in str((info.get("event") or {}).get("name","")).lower(): continue
                    all_rows.extend(parse_match(obj, source_name))
                    match_count+=1
                except (ValueError, KeyError, TypeError):
                    continue
    if not all_rows:
        raise ValueError("No match records were parsed. Try another dataset or check the Cricsheet download.")
    frame=pd.DataFrame(all_rows)
    keys=["Gender","Format","Competition","Season","Player","Team"]
    sum_cols=["Matches","Runs","Dismissals","Centuries","Half-centuries","Fours","Sixes","Wickets","Runs Conceded","Legal Balls Bowled","Five-wicket Hauls","Catches","Run Outs","Stumpings"]
    max_cols=["Highest Score"]
    agg_spec={c:(c,"sum") for c in sum_cols}
    agg_spec.update({c:(c,"max") for c in max_cols})
    agg_spec["Balls Faced"]=("Balls Faced","sum")
    agg_spec["Legal Balls Bowled"]=("Legal Balls Bowled","sum")
    grouped=frame.groupby(keys, dropna=False).agg(**agg_spec).reset_index()
    # Derived metrics must be calculated after aggregation, not averaged across matches.
    grouped["Batting Average"]=grouped.apply(lambda r:_safe_div(r["Runs"],r["Dismissals"]),axis=1)
    grouped["Strike Rate"]=grouped.apply(lambda r:_safe_div(r["Runs"]*100, r["Balls Faced"]),axis=1)
    grouped["Bowling Average"]=grouped.apply(lambda r:_safe_div(r["Runs Conceded"],r["Wickets"]),axis=1)
    grouped["Economy"]=grouped.apply(lambda r:_safe_div(r["Runs Conceded"]*6,r["Legal Balls Bowled"]),axis=1)
    grouped["Bowling Strike Rate"]=grouped.apply(lambda r:_safe_div(r["Legal Balls Bowled"],r["Wickets"]),axis=1)
    grouped["Source"]="Cricsheet ball-by-ball data"
    grouped["Role"]="Not supplied by source"
    grouped["Matches"]=grouped["Matches"].astype(int)
    return grouped, match_count

def linear_search_names(rows, query):
    q=query.casefold()
    return [name for name in sorted({str(r["Player"]) for r in rows}, key=str.casefold) if q in name.casefold()]

def binary_search_names(rows, query):
    names=sorted({str(r["Player"]) for r in rows}, key=str.casefold)
    q=query.casefold()
    lo,hi=0,len(names)-1
    while lo<=hi:
        mid=(lo+hi)//2
        if names[mid].casefold()==q: return names[mid]
        if names[mid].casefold()<q: lo=mid+1
        else: hi=mid-1
    return None

with st.sidebar:
    st.header("Dataset selection")
    st.caption("Real match-by-match data downloaded from Cricsheet when you load a dataset.")
    selected=st.multiselect("Choose datasets", list(SOURCES.keys()), default=["IPL (Men)","WPL (Women)"])
    st.caption("For men's and women's coverage, select the relevant datasets. IPL and WPL are separate competitions.")
    load=st.button("⬇️ Load real cricket statistics", type="primary", use_container_width=True)
    st.divider()
    st.caption("Cricsheet dataset: open match data. See source and coverage notes at cricsheet.org.")

if "cricrank_data" not in st.session_state: st.session_state.cricrank_data=None
if load:
    if not selected:
        st.warning("Select at least one dataset.")
    else:
        try:
            with st.spinner("Downloading and processing real Cricsheet match files. Large datasets may take a few minutes..."):
                data, matches=load_real_stats(tuple(selected))
            st.session_state.cricrank_data=data
            st.session_state.matches_loaded=matches
            st.session_state.loaded_sources=list(selected)
            st.success(f"Loaded {matches:,} real matches and aggregated {len(data):,} player/team/competition/season records.")
        except Exception as e:
            st.error(f"Dataset loading failed: {e}")
            st.info("Try one dataset first (for example IPL (Men) or WPL (Women)).")

df=st.session_state.cricrank_data
if df is None:
    st.info("### Start with real cricket data\nSelect one or more datasets in the sidebar and click **Load real cricket statistics**. No fictional/demo player records are included.")
    st.markdown("#### Available source coverage")
    st.dataframe(pd.DataFrame([
        ["IPL (Men)","Indian Premier League","Men"],
        ["WPL (Women)","Women's Premier League","Women"],
        ["Test (Men/Women)","International Test matches","Both"],
        ["ODI (Men/Women)","International One Day Internationals","Both"],
        ["T20I (Men/Women)","International T20 Internationals","Both"],
        ["World Cups","Men's and Women's ODI/T20 World Cups","Both"],
    ],columns=["Dataset","Coverage","Gender"]),hide_index=True,use_container_width=True)
    st.caption("Source: Cricsheet. Match coverage and data availability vary by format and gender.")
    st.stop()

st.sidebar.divider()
gender=st.sidebar.multiselect("Gender", sorted(df.Gender.dropna().unique()), default=sorted(df.Gender.dropna().unique()))
d=df[df.Gender.isin(gender)].copy()
formats=sorted(d.Format.dropna().unique())
fmt=st.sidebar.multiselect("Format",formats,default=formats)
d=d[d.Format.isin(fmt)]
competitions=sorted(d.Competition.dropna().unique())
comp=st.sidebar.multiselect("Competition",competitions,default=competitions)
d=d[d.Competition.isin(comp)]
seasons=sorted(d.Season.dropna().astype(str).unique(),reverse=True)
season=st.sidebar.selectbox("Season",["All seasons"]+seasons)
if season!="All seasons": d=d[d.Season.astype(str)==season]
teams=sorted(d.Team.dropna().unique())
team=st.sidebar.selectbox("Team",["All teams"]+teams)
if team!="All teams": d=d[d.Team==team]
q=st.sidebar.text_input("Search player name")
if q:
    records=d.to_dict("records")
    matches=linear_search_names(records,q)
    exact=binary_search_names(records,q)
    d=d[d.Player.isin(matches)]
    if exact: st.sidebar.caption(f"Exact binary-search match: {exact}")
    else: st.sidebar.caption(f"Linear search matches: {len(matches)}")
category=st.sidebar.radio("Statistics",["Batting","Bowling","Fielding"])
keys={"Batting":BAT,"Bowling":BOWL,"Fielding":FIELD}
key=st.sidebar.selectbox("Sort players by",keys[category])
descending=st.sidebar.radio("Order",["Highest first","Lowest first"],index=1 if key in ("Economy","Bowling Average") else 0)=="Highest first"
algo=st.sidebar.selectbox("Sorting algorithm",["Bubble","Selection","Insertion","Merge","Quick","Heap"],index=3)
minimum=st.sidebar.number_input("Minimum matches",min_value=1,value=1)
d=d[d.Matches>=minimum].dropna(subset=[key]).copy()
if d.empty:
    st.warning("No records match these filters. Change the filters or lower minimum matches.")
    st.stop()
rows=d.to_dict("records")
start=time.perf_counter_ns()
sorted_rows, comparisons=sort_records(rows,key,algo,descending)
elapsed=(time.perf_counter_ns()-start)/1e6
ranked=pd.DataFrame(sorted_rows).reset_index(drop=True)
ranked.insert(0,"Rank",range(1,len(ranked)+1))
st.caption(f"Source: Cricsheet • {st.session_state.matches_loaded:,} matches loaded • Selected datasets: {', '.join(st.session_state.loaded_sources)}")
m1,m2,m3=st.columns(3)
m1.metric("Player records",f"{len(ranked):,}")
m2.metric("Algorithm comparisons",f"{comparisons:,}")
m3.metric("Sort time",f"{elapsed:.3f} ms")
tab1,tab2,tab3=st.tabs(["🏆 Leaderboard","👥 Compare players","⚙️ Algorithm lab"])
with tab1:
    st.subheader(f"{key} leaderboard")
    show=["Rank","Gender","Player","Team","Competition","Format","Season","Matches"]+keys[category]
    st.dataframe(ranked[show],hide_index=True,use_container_width=True)
    st.bar_chart(ranked.head(12).set_index("Player")[key])
    st.download_button("Download filtered real statistics (CSV)",ranked.to_csv(index=False).encode("utf-8"),"cricrank_real_statistics.csv","text/csv")
with tab2:
    choices=ranked.Player.drop_duplicates().tolist()
    selected_players=st.multiselect("Choose players to compare",choices,default=choices[:min(3,len(choices))])
    st.dataframe(ranked[ranked.Player.isin(selected_players)][["Gender","Player","Team","Competition","Format","Season","Matches"]+keys[category]],hide_index=True,use_container_width=True)
with tab3:
    st.write("Each custom algorithm sorts the same filtered records. Timings are machine-dependent.")
    if st.button("Run six-algorithm benchmark"):
        report=[]
        for method in ["Bubble","Selection","Insertion","Merge","Quick","Heap"]:
            samples=[]; final_comparisons=0; correct=False
            for _ in range(3):
                t=time.perf_counter_ns()
                out, n=sort_records(rows,key,method,descending)
                samples.append((time.perf_counter_ns()-t)/1e6)
                final_comparisons=n
                correct=[x[key] for x in out]==sorted([x[key] for x in rows],key=lambda v:(v is None,v),reverse=descending)
            report.append({"Algorithm":method,"Median time (ms)":round(sorted(samples)[1],4),"Comparisons":final_comparisons,"Correct":correct})
        result=pd.DataFrame(report)
        st.dataframe(result,hide_index=True,use_container_width=True)
        st.bar_chart(result.set_index("Algorithm")["Median time (ms)"])
st.caption("Limitations: Cricsheet is ball-by-ball match data, not a complete official career register. Awards, titles, player roles and some fielding/scorecard details are not provided consistently; these are not fabricated or inferred.")
st.markdown("[Cricsheet downloads](https://cricsheet.org/downloads/) · [Data format documentation](https://cricsheet.org/format/json/)")
