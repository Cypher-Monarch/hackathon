"""MuseumMate web interface. Data is persisted through the existing JSON storage layer."""

from datetime import date, timedelta
import json
import pandas as pd
import streamlit as st

from storage import DB_FILE, TABLES, load_db, save_db, export_table_csv, import_table_csv
from analytics import (
    visitor_counts_by_day, visitor_counts_by_month, visitor_counts_by_category,
    visitor_counts_by_exhibition, exhibition_revenue, revenue_per_visitor,
    tour_occupancy, popular_tour_slots, upcoming_inspections, exhibition_comparison,
    gallery_popularity,
)
from visitors import ticket_total, TICKET_PRICES, GROUP_MINIMUM, GROUP_DISCOUNT_RATE

st.set_page_config(page_title="MuseumMate · Museum operations", page_icon="🏛️", layout="wide", initial_sidebar_state="expanded")

# Load the real project stylesheet instead of relying on Streamlit's light defaults.
from pathlib import Path as _Path
_css_path = _Path(__file__).resolve().parent / "styles" / "museummate.css"
st.markdown(f"<style>{_css_path.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)

if "db" not in st.session_state:
    st.session_state.db = load_db()

db = st.session_state.db

def persist():
    save_db(db)
    st.toast("Changes saved to data/museum_data.json", icon="✓")

def metric(label, value, note=""):
    st.markdown(f'<div class="metric-card"><div class="metric-label">{label}</div><div class="metric-value">{value}</div><div class="metric-note">{note}</div></div>', unsafe_allow_html=True)

def frame(records, index_name="ID"):
    if not records:
        return pd.DataFrame()
    rows=[]
    for rid, record in records.items():
        rows.append({index_name:rid, **{k: (", ".join(v) if isinstance(v,list) else v) for k,v in record.items()}})
    return pd.DataFrame(rows)

def select_id(table, label="Record"):
    options=list(db[table].keys())
    if not options:
        st.info(f"No {table.replace('_',' ')} records yet.")
        return None
    return st.selectbox(label, options, format_func=lambda x: f"{x} · {db[table][x].get('name', db[table][x].get('title', db[table][x].get('guide_name', x)))}")

def table_view(table, title=None):
    st.subheader(title or table.replace('_',' ').title())
    data=frame(db[table])
    if data.empty: st.info("No records yet.")
    else: st.dataframe(data, use_container_width=True, hide_index=True)

def export_csv_button(table):
    if st.button(f"Export {table.replace('_',' ')} CSV", key=f"export_{table}"):
        path=export_table_csv(db,table)
        st.success(f"Exported to {path}")

# Sidebar navigation
with st.sidebar:
    st.markdown("## 🏛️ MuseumMate")
    st.caption("Collection · Visitors · Insights")
    page=st.radio("Workspace", ["Overview","Collection","Galleries & exhibitions","Visitors & tickets","Guided tours","Analytics","Reports & data"], label_visibility="collapsed", key="workspace")
    st.divider()
    st.caption("LOCAL DATABASE")
    st.code(str(DB_FILE), language=None)
    st.caption("Autosaves after each successful change")

if page == "Overview":
    active=sum(e.get("start_date","") <= date.today().isoformat() <= e.get("end_date","") for e in db["exhibitions"].values())
    revenue=sum(float(t.get("price",0)) for t in db["tickets"].values() if t.get("status")!="Cancelled")
    visitors=sum(int(t.get("quantity",1)) for t in db["tickets"].values() if t.get("status")=="Attended")
    st.markdown('<div class="hero"><div class="hero-kicker">Museum operations workspace</div><h1>Every artefact has a story.</h1><p>Keep the collection organised, welcome visitors, and understand what is happening across your museum.</p></div>',unsafe_allow_html=True)
    c=st.columns(4)
    with c[0]: metric("Collection items",len(db["items"]),"Registered artefacts")
    with c[1]: metric("Active exhibitions",active,"Running today")
    with c[2]: metric("Visitors attended",visitors,"Across attended tickets")
    with c[3]: metric("Recorded revenue",f"₹{revenue:,.0f}","Excluding cancelled tickets")
    st.write("")
    left,right=st.columns([1.2,1])
    with left:
        st.subheader("Visitor activity")
        daily=visitor_counts_by_day(db)
        if daily: st.bar_chart(pd.Series(daily,name="Visitors"), color="#8067bd")
        else: st.info("Attendance data will appear here once tickets are marked Attended.")
    with right:
        st.subheader("Current exhibitions")
        today=date.today().isoformat()
        active_rows=[{"Exhibition":e.get("title"),"Theme":e.get("theme"),"Ends":e.get("end_date")} for e in db["exhibitions"].values() if e.get("start_date","")<=today<=e.get("end_date","")]
        if active_rows: st.dataframe(pd.DataFrame(active_rows),use_container_width=True,hide_index=True)
        else: st.info("No exhibitions are active today.")
    st.subheader("Quick actions")
    q=st.columns(3)
    with q[0]:
        if st.button("＋ Register visitor",use_container_width=True): st.session_state.workspace="Visitors & tickets"; st.rerun()
    with q[1]:
        if st.button("＋ Add collection item",use_container_width=True): st.session_state.workspace="Collection"; st.rerun()
    with q[2]:
        if st.button("View analytics",use_container_width=True): st.session_state.workspace="Analytics"; st.rerun()

elif page == "Collection":
    st.markdown("# Collection")
    st.caption("Catalogue artefacts, track their condition, and manage display placements.")
    tabs=st.tabs(["Browse items","Add item","Conservation","Placements"])
    with tabs[0]:
        table_view("items","Collection catalogue")
        rid=select_id("items","Inspect item")
        if rid:
            st.json({"id":rid,**db["items"][rid]})
            if st.button("Delete item",type="secondary"):
                if any(p.get("item_id")==rid for p in db["placements"].values()) or any(x.get("item_id")==rid for x in db["conservation"].values()): st.error("This item is referenced by placement or conservation history.")
                else: del db["items"][rid]; persist(); st.rerun()
    with tabs[1]:
        with st.form("add_item"):
            a,b=st.columns(2); rid=a.text_input("Item ID"); name=b.text_input("Item name")
            category=a.text_input("Category"); period=b.text_input("Period"); origin=a.text_input("Origin")
            acquired=b.date_input("Acquisition date",value=date.today()); status=a.selectbox("Status",["Available","Displayed","Under Conservation"]); copies=b.number_input("Number of copies",min_value=1,value=1)
            ok=st.form_submit_button("Add to collection",type="primary")
        if ok:
            if not rid.strip() or not name.strip(): st.error("Item ID and item name are required.")
            elif rid in db["items"]: st.error("That item ID already exists.")
            else: db["items"][rid]={"name":name,"category":category,"period":period,"origin":origin,"acquisition_date":acquired.isoformat(),"status":status,"copies":int(copies)}; persist(); st.rerun()
    with tabs[2]:
        table_view("conservation","Conservation history")
        with st.form("add_conservation"):
            rid=st.text_input("Conservation record ID"); item=st.selectbox("Item",list(db["items"]),format_func=lambda x:f"{x} · {db['items'][x].get('name','')}") if db["items"] else None
            a,b=st.columns(2); inspected=a.date_input("Inspection date",value=date.today()); next_date=b.date_input("Next inspection",value=date.today()+timedelta(days=90))
            condition=st.selectbox("Condition",["Excellent","Good","Fair","Poor","Critical"]); action=st.text_area("Required action")
            ok=st.form_submit_button("Save inspection",type="primary")
        if ok:
            if not rid.strip() or rid in db["conservation"]: st.error("Enter a unique record ID.")
            elif not item: st.error("Add an item first.")
            else: db["conservation"][rid]={"item_id":item,"inspection_date":inspected.isoformat(),"condition":condition,"required_action":action,"next_inspection_date":next_date.isoformat()}; persist(); st.rerun()
    with tabs[3]:
        table_view("placements","Display placements")
        with st.form("add_placement"):
            rid=st.text_input("Placement ID"); item=st.selectbox("Item",list(db["items"]),format_func=lambda x:f"{x} · {db['items'][x].get('name','')}") if db["items"] else None
            gallery=st.selectbox("Gallery",list(db["galleries"]),format_func=lambda x:f"{x} · {db['galleries'][x].get('name','')}") if db["galleries"] else None
            a,b=st.columns(2); start=a.date_input("Display starts",value=date.today()); end=b.date_input("Display ends",value=date.today()+timedelta(days=30))
            ok=st.form_submit_button("Place item",type="primary")
        if ok:
            if not rid.strip() or rid in db["placements"]: st.error("Enter a unique placement ID.")
            elif not item or not gallery: st.error("Create an item and gallery first.")
            elif end<start: st.error("End date cannot precede start date.")
            else:
                overlap=sum(1 for p in db["placements"].values() if p["item_id"]==item and start.isoformat()<=p["end_date"] and p["start_date"]<=end.isoformat())
                if overlap>=int(db["items"][item].get("copies",1)): st.error("All copies are already placed during this period.")
                else: db["placements"][rid]={"item_id":item,"gallery_id":gallery,"start_date":start.isoformat(),"end_date":end.isoformat()}; db["items"][item]["status"]="Displayed"; persist(); st.rerun()

elif page == "Galleries & exhibitions":
    st.markdown("# Galleries & exhibitions")
    g,e=st.tabs(["Galleries","Exhibitions"])
    with g:
        table_view("galleries")
        with st.form("add_gallery"):
            rid=st.text_input("Gallery ID"); name=st.text_input("Gallery name"); a,b=st.columns(2); floor=a.text_input("Floor"); capacity=b.number_input("Visitor capacity",min_value=1,value=100); theme=st.text_input("Theme")
            ok=st.form_submit_button("Create gallery",type="primary")
        if ok:
            if not rid.strip() or not name.strip(): st.error("Gallery ID and name are required.")
            elif rid in db["galleries"]: st.error("Gallery ID already exists.")
            else: db["galleries"][rid]={"name":name,"floor":floor,"capacity":int(capacity),"theme":theme}; persist(); st.rerun()
    with e:
        table_view("exhibitions")
        with st.form("add_exhibition"):
            rid=st.text_input("Exhibition ID"); title=st.text_input("Title"); theme=st.text_input("Theme"); a,b=st.columns(2); start=a.date_input("Start date",value=date.today()); end=b.date_input("End date",value=date.today()+timedelta(days=60)); fee=st.number_input("Entry fee (₹)",min_value=0.0,value=0.0,step=10.0)
            ok=st.form_submit_button("Create exhibition",type="primary")
        if ok:
            if not rid.strip() or not title.strip(): st.error("Exhibition ID and title are required.")
            elif rid in db["exhibitions"]: st.error("Exhibition ID already exists.")
            elif end<start: st.error("End date cannot precede start date.")
            else: db["exhibitions"][rid]={"title":title,"theme":theme,"start_date":start.isoformat(),"end_date":end.isoformat(),"entry_fee":float(fee)}; persist(); st.rerun()

elif page == "Visitors & tickets":
    st.markdown("# Visitors & tickets")
    v,t=st.tabs(["Visitors","Tickets"])
    with v:
        table_view("visitors","Visitor register")
        with st.form("add_visitor"):
            rid=st.text_input("Visitor ID"); name=st.text_input("Full name"); contact=st.text_input("Contact number"); a,b=st.columns(2); category=a.selectbox("Category",["Adult","Student","Child","Group"]); visit=b.date_input("Visit date",value=date.today())
            ok=st.form_submit_button("Register visitor",type="primary")
        if ok:
            if not rid.strip() or not name.strip(): st.error("Visitor ID and name are required.")
            elif rid in db["visitors"]: st.error("Visitor ID already exists.")
            else: db["visitors"][rid]={"name":name,"contact":contact,"category":category,"visit_date":visit.isoformat()}; persist(); st.rerun()
    with t:
        table_view("tickets","Ticket register")
        with st.form("add_ticket"):
            rid=st.text_input("Ticket ID"); visitor=st.selectbox("Visitor",list(db["visitors"]),format_func=lambda x:f"{x} · {db['visitors'][x].get('name','')}") if db["visitors"] else None
            exhibition=st.selectbox("Exhibition",list(db["exhibitions"]),format_func=lambda x:f"{x} · {db['exhibitions'][x].get('title','')}") if db["exhibitions"] else None
            a,b=st.columns(2); kind=a.selectbox("Ticket type",["Adult","Student","Child","Group"]); quantity=b.number_input("Quantity",min_value=1,value=1)
            status=st.selectbox("Status",["Booked","Attended","Cancelled","Missed"])
            fee=float(db["exhibitions"].get(exhibition,{}).get("entry_fee",0)) if exhibition else 0
            preview=ticket_total(kind,int(quantity),fee)
            st.caption(f"Calculated total: ₹{preview:,.2f}" + (f" · 15% group discount applies from {GROUP_MINIMUM} visitors" if kind=="Group" and quantity>=GROUP_MINIMUM else ""))
            ok=st.form_submit_button("Issue ticket",type="primary")
        if ok:
            if not rid.strip() or rid in db["tickets"]: st.error("Enter a unique ticket ID.")
            elif not visitor or not exhibition: st.error("Register a visitor and create an exhibition first.")
            else: db["tickets"][rid]={"visitor_id":visitor,"exhibition_id":exhibition,"ticket_type":kind,"quantity":int(quantity),"price":preview,"status":status}; persist(); st.rerun()
        ticket_id=select_id("tickets","Update ticket status")
        if ticket_id:
            new_status=st.selectbox("New status",["Booked","Attended","Cancelled","Missed"],index=["Booked","Attended","Cancelled","Missed"].index(db["tickets"][ticket_id].get("status","Booked")),key="ticket_status")
            if st.button("Update status",type="primary"): db["tickets"][ticket_id]["status"]=new_status; persist(); st.rerun()

elif page == "Guided tours":
    st.markdown("# Guided tours")
    table_view("tours","Scheduled tours")
    with st.form("add_tour"):
        rid=st.text_input("Tour ID"); guide=st.text_input("Guide name"); galleries=st.multiselect("Galleries",list(db["galleries"]),format_func=lambda x:f"{x} · {db['galleries'][x].get('name','')}")
        a,b,c=st.columns(3); tour_date=a.date_input("Date",value=date.today()+timedelta(days=1)); tour_time=b.time_input("Time"); capacity=c.number_input("Maximum group size",min_value=1,value=15)
        ok=st.form_submit_button("Schedule tour",type="primary")
    if ok:
        if not rid.strip() or rid in db["tours"]: st.error("Enter a unique tour ID.")
        elif not galleries: st.error("Select at least one gallery.")
        else: db["tours"][rid]={"guide_name":guide,"gallery_list":galleries,"date":tour_date.isoformat(),"time":tour_time.strftime("%H:%M"),"max_group_size":int(capacity)}; persist(); st.rerun()
    st.divider(); st.subheader("Book a tour")
    with st.form("book_tour"):
        bid=st.text_input("Booking ID"); tour=st.selectbox("Tour",list(db["tours"]),format_func=lambda x:f"{x} · {db['tours'][x].get('date')} {db['tours'][x].get('time')}") if db["tours"] else None
        visitor=st.selectbox("Visitor",list(db["visitors"]),format_func=lambda x:f"{x} · {db['visitors'][x].get('name','')}") if db["visitors"] else None
        participants=st.number_input("Participants",min_value=1,value=1); ok=st.form_submit_button("Confirm booking",type="primary")
    if ok:
        used=sum(int(x["participants"]) for x in db["tour_bookings"].values() if x["tour_id"]==tour and x.get("status")=="Booked") if tour else 0
        if not bid.strip() or bid in db["tour_bookings"]: st.error("Enter a unique booking ID.")
        elif not tour or not visitor: st.error("Create a tour and register a visitor first.")
        elif used+participants>int(db["tours"][tour]["max_group_size"]): st.error(f"Capacity exceeded ({used}/{db['tours'][tour]['max_group_size']} already booked).")
        else: db["tour_bookings"][bid]={"tour_id":tour,"visitor_id":visitor,"participants":int(participants),"status":"Booked"}; persist(); st.rerun()
    table_view("tour_bookings","Tour bookings")
    booking=select_id("tour_bookings","Update booking status")
    if booking:
        status=st.selectbox("Booking status",["Booked","Attended","Cancelled","Missed"],index=["Booked","Attended","Cancelled","Missed"].index(db["tour_bookings"][booking].get("status","Booked")),key="booking_status")
        if st.button("Save booking status",type="primary"): db["tour_bookings"][booking]["status"]=status; persist(); st.rerun()

elif page == "Analytics":
    st.markdown("# Analytics")
    st.caption("Attendance counts include tickets marked Attended. Cancelled tickets are excluded from revenue.")
    a,b,c,d=st.columns(4)
    with a: metric("Attended visitors",sum(visitor_counts_by_category(db).values()),"Ticket quantities")
    with b: metric("Revenue",f"₹{sum(exhibition_revenue(db).values()):,.0f}","Non-cancelled tickets")
    with c: metric("Revenue / visitor",f"₹{revenue_per_visitor(db):,.0f}","Unique attending visitors")
    with d: metric("Tour sessions",len(db["tours"]),"Scheduled tours")
    st.subheader("Attendance over time")
    daily=visitor_counts_by_day(db); monthly=visitor_counts_by_month(db)
    if daily: st.line_chart(pd.Series(daily,name="Daily visitors"),color="#6550a4")
    else: st.info("No attended tickets to chart yet.")
    col1,col2=st.columns(2)
    with col1:
        st.subheader("Visitors by ticket category"); x=visitor_counts_by_category(db)
        if x: st.bar_chart(pd.Series(x),color="#9a789f")
        st.subheader("Exhibition revenue"); x=exhibition_revenue(db)
        if x: st.bar_chart(pd.Series({db['exhibitions'].get(k,{}).get('title',k):v for k,v in x.items()}),color="#b87969")
    with col2:
        st.subheader("Tour occupancy")
        occ=tour_occupancy(db)
        if occ: st.dataframe(pd.DataFrame([{"Tour":k,"Date":v["date"],"Time":v["time"],"Participants":v["booked_participants"],"Capacity":v["capacity"],"Occupancy %":v["occupancy_percent"]} for k,v in occ.items()]),use_container_width=True,hide_index=True)
        st.subheader("Upcoming conservation inspections")
        due=upcoming_inspections(db)
        if due: st.dataframe(frame(due),use_container_width=True,hide_index=True)
        else: st.caption("No inspections due in the next 30 days.")
    st.subheader("Exhibition comparison")
    comparison=exhibition_comparison(db)
    if comparison: st.dataframe(pd.DataFrame(comparison),use_container_width=True,hide_index=True)
    st.caption("Gallery popularity is an estimate because the data model does not directly associate individual exhibition tickets with galleries.")

elif page == "Reports & data":
    st.markdown("# Reports & data")
    st.subheader("Operational summary")
    active=sum(e.get("start_date","")<=date.today().isoformat()<=e.get("end_date","") for e in db["exhibitions"].values())
    rows=[("Collection items",len(db["items"])),("Galleries",len(db["galleries"])),("Active exhibitions",active),("Registered visitors",len(db["visitors"])),("Tickets",len([t for t in db["tickets"].values() if t.get("status")!="Cancelled"])),("Tour bookings",len([b for b in db["tour_bookings"].values() if b.get("status")!="Cancelled"]))]
    st.dataframe(pd.DataFrame(rows,columns=["Metric","Value"]),use_container_width=True,hide_index=True)
    st.subheader("Browse records")
    table=st.selectbox("Data table",TABLES)
    table_view(table)
    st.subheader("CSV export")
    for table_name in TABLES:
        data=frame(db[table_name])
        csv=data.to_csv(index=False).encode("utf-8") if not data.empty else b""
        st.download_button(f"Download {table_name}.csv",data=csv,file_name=f"{table_name}.csv",mime="text/csv",key=f"dl_{table_name}",disabled=data.empty)
    st.subheader("CSV import")
    target=st.selectbox("Import into table",TABLES)
    uploaded=st.file_uploader("Choose a CSV file",type=["csv"])
    if uploaded and st.button("Import and merge records",type="primary"):
        import tempfile, os
        with tempfile.NamedTemporaryFile(delete=False,suffix=".csv") as temp:
            temp.write(uploaded.getvalue()); temp_path=temp.name
        try:
            count=import_table_csv(db,target,temp_path); persist(); st.success(f"Imported {count} records into {target}."); st.rerun()
        except Exception as exc: st.error(f"Import failed: {exc}")
        finally: os.unlink(temp_path)
    st.subheader("Database backup")
    st.download_button("Download full JSON database",data=json.dumps(db,ensure_ascii=False,indent=2),file_name="museum_data.json",mime="application/json")

# Persist only through explicit mutations; keep the in-memory state aligned after reruns.
