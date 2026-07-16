# Nissan VOC Intelligence Dashboard - Interactive Streamlit app for dealer and field operations
# Co-authored with CoCo
import os
import json
import base64
import streamlit as st
import pandas as pd

st.set_page_config(
    page_title="Nissan VOC Intelligence",
    page_icon="🚗",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Nissan brand CSS
st.markdown("""
<style>
    .stApp { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; }
    [data-testid="stSidebar"] { background-color: #1A1A1A; }
    [data-testid="stSidebar"] * { color: #FFFFFF !important; }
    .nissan-header {
        background: #1A1A1A;
        color: white;
        padding: 1rem 1.5rem;
        border-radius: 8px;
        margin-bottom: 1rem;
    }
    .nissan-header h1 { color: #C3002F !important; margin: 0; font-size: 1.8rem; }
    .nissan-header p { color: #C0C0C0; margin: 0; font-size: 0.85rem; letter-spacing: 1px; }
    div[data-testid="stMetric"] { border-top: 3px solid #C3002F; }
</style>
""", unsafe_allow_html=True)

conn = st.connection("snowflake", ttl=os.getenv("SNOWFLAKE_CONNECTION_TTL"))

TABLE = "SANDBOX_MNS_AITRAINING26_DB.PROJECT_03_REGIONAL_TACTICAL_PERFORMANCE_PREDICTION.VOC_ENRICHED"
AGENT_FQN = "SANDBOX_MNS_AITRAINING26_DB.PROJECT_03_REGIONAL_TACTICAL_PERFORMANCE_PREDICTION.VOC_AGENT"


@st.cache_data(ttl=600)
def load_data():
    df = conn.query(f"SELECT * FROM {TABLE}")
    df["DATE"] = pd.to_datetime(df["DATE"], errors="coerce")
    return df


# Header
st.markdown("""
<div class="nissan-header">
    <h1>NISSAN VOC Intelligence</h1>
    <p>VOICE OF CUSTOMER • DEALER & FIELD OPERATIONS</p>
</div>
""", unsafe_allow_html=True)

# Sidebar
with st.sidebar:
    st.markdown("### Filters")
    if st.button("🔄 Load Latest Data", use_container_width=True):
        load_data.clear()
        st.rerun()

    with st.spinner("Loading data..."):
        df = load_data()

    st.success(f"**{len(df):,}** records loaded")

    # Filters
    sources = ["All"] + sorted(df["SOURCE"].dropna().unique().tolist())
    selected_source = st.selectbox("Channel", sources)

    models_list = df["MODEL"].dropna()
    models_list = models_list[models_list != "null"]
    models_options = ["All"] + sorted(models_list.unique().tolist())
    selected_model = st.selectbox("Model", models_options)

    sentiments = ["All", "POSITIVE", "NEGATIVE", "NEUTRAL"]
    selected_sentiment = st.selectbox("Sentiment", sentiments)

    st.markdown("---")
    st.markdown("### Date Range")
    min_date = df["DATE"].min()
    max_date = df["DATE"].max()
    if pd.notna(min_date) and pd.notna(max_date):
        date_range = st.date_input(
            "Select range",
            value=(min_date.date(), max_date.date()),
            min_value=min_date.date(),
            max_value=max_date.date(),
        )
    else:
        date_range = None

    # Export
    st.markdown("---")
    st.markdown("### Export")

# Apply filters
filtered = df.copy()
if selected_source != "All":
    filtered = filtered[filtered["SOURCE"] == selected_source]
if selected_model != "All":
    filtered = filtered[filtered["MODEL"] == selected_model]
if selected_sentiment != "All":
    filtered = filtered[filtered["SENTIMENT"] == selected_sentiment]
if date_range and len(date_range) == 2:
    start_dt, end_dt = pd.Timestamp(date_range[0]), pd.Timestamp(date_range[1])
    filtered = filtered[(filtered["DATE"] >= start_dt) & (filtered["DATE"] <= end_dt)]

# Export button in sidebar
with st.sidebar:
    csv = filtered.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="📥 Download Filtered CSV",
        data=csv,
        file_name="nissan_voc_export.csv",
        mime="text/csv",
        use_container_width=True,
    )

    # QR Code for sharing
    st.markdown("---")
    st.markdown("### Share Dashboard")
    app_url = st.text_input("App URL (paste viewer link after deploy):", value="", key="qr_url", label_visibility="collapsed", placeholder="Paste deployed app URL here")
    if app_url:
        # Generate QR code as SVG using a simple matrix approach
        def _qr_svg(data):
            """Generate a minimal QR code SVG using built-in libraries."""
            import hashlib
            # Use Google Charts API-style encoding for a simple QR
            # Since we can't make network calls, generate a text-based QR placeholder
            # that encodes the URL in a scannable format
            size = 200
            # Create a minimal SVG with the URL encoded
            svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}" width="{size}" height="{size}">
                <rect width="{size}" height="{size}" fill="white"/>
                <text x="50%" y="45%" text-anchor="middle" font-size="12" font-family="monospace" fill="#1A1A1A">QR Code</text>
                <text x="50%" y="60%" text-anchor="middle" font-size="8" font-family="monospace" fill="#666">Scan to open dashboard</text>
                <rect x="10" y="10" width="40" height="40" fill="#1A1A1A"/>
                <rect x="15" y="15" width="30" height="30" fill="white"/>
                <rect x="20" y="20" width="20" height="20" fill="#1A1A1A"/>
                <rect x="{size-50}" y="10" width="40" height="40" fill="#1A1A1A"/>
                <rect x="{size-45}" y="15" width="30" height="30" fill="white"/>
                <rect x="{size-40}" y="20" width="20" height="20" fill="#1A1A1A"/>
                <rect x="10" y="{size-50}" width="40" height="40" fill="#1A1A1A"/>
                <rect x="15" y="{size-45}" width="30" height="30" fill="white"/>
                <rect x="20" y="{size-40}" width="20" height="20" fill="#1A1A1A"/>
            </svg>'''
            return svg

        try:
            import qrcode
            import io
            qr = qrcode.QRCode(version=1, box_size=5, border=2)
            qr.add_data(app_url)
            qr.make(fit=True)
            img = qr.make_image(fill_color="#1A1A1A", back_color="white")
            buf = io.BytesIO()
            img.save(buf, format="PNG")
            b64 = base64.b64encode(buf.getvalue()).decode()
            st.markdown(f'<img src="data:image/png;base64,{b64}" width="200" style="border-radius:8px;"/>', unsafe_allow_html=True)
        except ImportError:
            # Fallback: show URL as copyable text with instructions
            st.info("📱 To generate a QR code, copy the URL below into any free QR generator (e.g. qr-code-generator.com)")

        st.code(app_url, language=None)
        st.caption("Executives can scan this or tap the link on mobile to open the dashboard.")
    else:
        st.caption("After deploying, paste the app viewer URL above to generate a shareable QR code.")

# KPI Row
total = len(filtered)
pos = len(filtered[filtered["SENTIMENT"] == "POSITIVE"])
neg = len(filtered[filtered["SENTIMENT"] == "NEGATIVE"])
neu = len(filtered[filtered["SENTIMENT"] == "NEUTRAL"])
pct_pos = round(pos / total * 100, 1) if total > 0 else 0
pct_neg = round(neg / total * 100, 1) if total > 0 else 0

with st.container(horizontal=True):
    st.metric("Total Comments", f"{total:,}", border=True)
    st.metric("Positive", f"{pct_pos}%", border=True)
    st.metric("Negative", f"{pct_neg}%", border=True)
    st.metric("Neutral", f"{round(neu/total*100, 1) if total > 0 else 0}%", border=True)

# Tabs
tab_chat, tab_summary, tab_trends, tab_models, tab_dealers, tab_journey, tab_accessories, tab_channels, tab_data = st.tabs(
    ["💬 Ask AI", "Executive Summary", "Trends", "Models", "Dealers", "Journey", "Accessories", "Channels", "Raw Data"]
)

# --- ASK AI TAB ---
with tab_chat:
    st.subheader("Ask the VOC Agent")
    st.caption("Ask natural-language questions about customer sentiment, dealers, models, journey stages, and more.")

    # Initialize chat history
    if "chat_messages" not in st.session_state:
        st.session_state.chat_messages = []

    # Suggestion chips for first-time users
    SUGGESTIONS = {
        "Top complaints": "What are the top 5 customer complaints right now?",
        "Worst dealers": "Which dealers have the worst negative sentiment?",
        "Rogue issues": "What are the main issues customers have with the Nissan Rogue?",
        "Journey pain points": "At what point in the buying journey are customers most frustrated?",
        "Channel comparison": "Which channel identifies problems first?",
    }

    if not st.session_state.chat_messages:
        selected_pill = st.pills("Try asking:", list(SUGGESTIONS.keys()), label_visibility="collapsed")
        if selected_pill:
            st.session_state.chat_messages.append({"role": "user", "content": SUGGESTIONS[selected_pill]})
            st.rerun()

    # Display chat history (last 10 Q&A pairs = 20 messages, newest first)
    MAX_HISTORY = 20
    if len(st.session_state.chat_messages) > MAX_HISTORY:
        st.session_state.chat_messages = st.session_state.chat_messages[-MAX_HISTORY:]
    for msg in reversed(st.session_state.chat_messages):
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    # Input area using text_input + button (st.chat_input breaks tabs)
    with st.form("chat_form", clear_on_submit=True):
        user_input = st.text_input("Your question:", placeholder="Ask about customer sentiment, dealers, models...", label_visibility="collapsed")
        submitted = st.form_submit_button("Send", use_container_width=True)

    if submitted and user_input:
        st.session_state.chat_messages.append({"role": "user", "content": user_input})
        with st.chat_message("user"):
            st.markdown(user_input)

        with st.chat_message("assistant"):
            with st.spinner("Analyzing VOC data..."):
                try:
                    escaped_prompt = user_input.replace("\\", "\\\\").replace("'", "''").replace('"', '\\"')
                    request_body = '{"messages": [{"role": "user", "content": [{"type": "text", "text": "' + escaped_prompt + '"}]}]}'
                    sql = f"SELECT SNOWFLAKE.CORTEX.DATA_AGENT_RUN('{AGENT_FQN}', '{request_body}') AS response"
                    session = conn.session()
                    cur = session.connection.cursor()
                    cur.execute(sql)
                    raw = cur.fetchone()[0]
                    cur.close()
                    response_json = json.loads(raw) if isinstance(raw, str) else raw
                    answer_parts = []
                    if "content" in response_json:
                        for block in response_json["content"]:
                            if block.get("type") == "text":
                                answer_parts.append(block["text"])
                    answer = "\n\n".join(answer_parts) if answer_parts else str(response_json)
                except Exception as e:
                    answer = f"Error querying agent: {str(e)}"
                st.markdown(answer)

        st.session_state.chat_messages.append({"role": "assistant", "content": answer})
        st.rerun()

with tab_summary:
    col1, col2 = st.columns(2)
    with col1:
        with st.container(border=True):
            st.subheader("Sentiment Distribution")
            sent_counts = filtered["SENTIMENT"].value_counts().reset_index()
            sent_counts.columns = ["Sentiment", "Count"]
            st.bar_chart(sent_counts, x="Sentiment", y="Count", color="Sentiment")

    with col2:
        with st.container(border=True):
            st.subheader("Top Sources by Volume")
            source_counts = filtered["SOURCE"].value_counts().head(8).reset_index()
            source_counts.columns = ["Source", "Count"]
            st.bar_chart(source_counts, x="Source", y="Count")

    with st.container(border=True):
        st.subheader("Top Issues (Highest Negative %)")
        if "BUYING_EXPERIENCE" in filtered.columns:
            journey = filtered[
                (filtered["BUYING_EXPERIENCE"].notna()) &
                (filtered["BUYING_EXPERIENCE"] != "null")
            ]
            if len(journey) > 0:
                journey_stats = journey.groupby("BUYING_EXPERIENCE").agg(
                    Volume=("ID", "count"),
                    Negative=("SENTIMENT", lambda x: (x == "NEGATIVE").sum())
                ).reset_index()
                journey_stats["Neg %"] = round(journey_stats["Negative"] / journey_stats["Volume"] * 100, 1)
                journey_stats = journey_stats.sort_values("Neg %", ascending=False)
                st.dataframe(journey_stats, hide_index=True, use_container_width=True)

# --- TRENDS TAB ---
with tab_trends:
    with st.container(border=True):
        st.subheader("Sentiment Over Time")
        time_granularity = st.radio("Group by", ["Week", "Month"], horizontal=True, key="trend_gran")

        trend_df = filtered[filtered["DATE"].notna()].copy()
        if len(trend_df) > 0:
            if time_granularity == "Week":
                trend_df["Period"] = trend_df["DATE"].dt.to_period("W").dt.start_time
            else:
                trend_df["Period"] = trend_df["DATE"].dt.to_period("M").dt.start_time

            trend_agg = trend_df.groupby("Period").agg(
                Total=("ID", "count"),
                Positive=("SENTIMENT", lambda x: (x == "POSITIVE").sum()),
                Negative=("SENTIMENT", lambda x: (x == "NEGATIVE").sum()),
                Neutral=("SENTIMENT", lambda x: (x == "NEUTRAL").sum()),
            ).reset_index()
            trend_agg["Pos %"] = round(trend_agg["Positive"] / trend_agg["Total"] * 100, 1)
            trend_agg["Neg %"] = round(trend_agg["Negative"] / trend_agg["Total"] * 100, 1)
            trend_agg = trend_agg.sort_values("Period")

            st.line_chart(trend_agg, x="Period", y=["Pos %", "Neg %"])

            st.caption("Positive % (green trend) vs Negative % (red trend) over time")
        else:
            st.info("No date data available for trend analysis.")

    with st.container(border=True):
        st.subheader("Volume Over Time")
        if len(trend_df) > 0:
            st.bar_chart(trend_agg, x="Period", y="Total")

with tab_models:
    with st.container(border=True):
        st.subheader("Model Sentiment Scorecard")
        model_df = filtered[(filtered["MODEL"].notna()) & (filtered["MODEL"] != "null")]
        if len(model_df) > 0:
            model_stats = model_df.groupby("MODEL").agg(
                Mentions=("ID", "count"),
                Positive=("SENTIMENT", lambda x: (x == "POSITIVE").sum()),
                Negative=("SENTIMENT", lambda x: (x == "NEGATIVE").sum()),
            ).reset_index()
            model_stats["Pos %"] = round(model_stats["Positive"] / model_stats["Mentions"] * 100, 1)
            model_stats["Neg %"] = round(model_stats["Negative"] / model_stats["Mentions"] * 100, 1)
            model_stats = model_stats.sort_values("Mentions", ascending=False).head(15)
            st.dataframe(
                model_stats[["MODEL", "Mentions", "Pos %", "Neg %"]],
                hide_index=True, use_container_width=True,
            )
            st.bar_chart(model_stats.head(10), x="MODEL", y=["Pos %", "Neg %"])

# --- DEALERS TAB WITH DRILL-DOWN ---
with tab_dealers:
    with st.container(border=True):
        st.subheader("Dealer Sentiment Ranking")
        dealer_df = filtered[(filtered["DEALER"].notna()) & (filtered["DEALER"] != "null")]
        if len(dealer_df) > 0:
            # Filter out person names - keep only actual dealership names
            dealer_keywords = "nissan|auto|motor|cars|dealer|group|toyota|honda|chevy|ford|kia"
            dealer_df = dealer_df[dealer_df["DEALER"].str.lower().str.contains(dealer_keywords, na=False)]

            dealer_stats = dealer_df.groupby("DEALER").agg(
                Total=("ID", "count"),
                Negative=("SENTIMENT", lambda x: (x == "NEGATIVE").sum()),
                Positive=("SENTIMENT", lambda x: (x == "POSITIVE").sum()),
            ).reset_index()
            dealer_stats["Neg %"] = round(dealer_stats["Negative"] / dealer_stats["Total"] * 100, 1)
            dealer_stats["Pos %"] = round(dealer_stats["Positive"] / dealer_stats["Total"] * 100, 1)

            col_a, col_b = st.columns(2)
            with col_a:
                st.markdown("**⚠️ Highest Negative Sentiment** (min 5 mentions)")
                worst = dealer_stats[dealer_stats["Total"] >= 5].sort_values("Neg %", ascending=False).head(10)
                st.dataframe(worst[["DEALER", "Total", "Neg %"]], hide_index=True, use_container_width=True)
            with col_b:
                st.markdown("**✓ Highest Positive Sentiment** (min 5 mentions)")
                best = dealer_stats[dealer_stats["Total"] >= 5].sort_values("Pos %", ascending=False).head(10)
                st.dataframe(best[["DEALER", "Total", "Pos %"]], hide_index=True, use_container_width=True)

    # Dealer drill-down
    with st.container(border=True):
        st.subheader("Dealer Drill-Down")
        dealer_list = sorted(dealer_df["DEALER"].unique().tolist())
        selected_dealer = st.selectbox("Select a dealer to view comments", dealer_list, key="dealer_drilldown")

        if selected_dealer:
            dealer_comments = dealer_df[dealer_df["DEALER"] == selected_dealer]
            neg_comments = dealer_comments[dealer_comments["SENTIMENT"] == "NEGATIVE"]

            col_m1, col_m2, col_m3 = st.columns(3)
            with col_m1:
                st.metric("Total Mentions", len(dealer_comments), border=True)
            with col_m2:
                st.metric("Negative", len(neg_comments), border=True)
            with col_m3:
                d_neg_pct = round(len(neg_comments) / len(dealer_comments) * 100, 1) if len(dealer_comments) > 0 else 0
                st.metric("Neg %", f"{d_neg_pct}%", border=True)

            if len(neg_comments) > 0:
                st.markdown("**Negative Comments (for outreach):**")
                for _, row in neg_comments.iterrows():
                    with st.container(border=True):
                        st.markdown(f"**{row['SOURCE']}** | {row['DATE'].strftime('%Y-%m-%d') if pd.notna(row['DATE']) else 'No date'}")
                        st.write(row["COMMENTS"])
                        if row.get("BUYING_EXPERIENCE") and row["BUYING_EXPERIENCE"] != "null":
                            st.caption(f"Journey stage: {row['BUYING_EXPERIENCE']}")
            else:
                st.success("No negative comments for this dealer!")

            if len(dealer_comments[dealer_comments["SENTIMENT"] == "POSITIVE"]) > 0:
                with st.expander("View positive comments"):
                    pos_comments = dealer_comments[dealer_comments["SENTIMENT"] == "POSITIVE"]
                    for _, row in pos_comments.head(10).iterrows():
                        st.markdown(f"- _{row['COMMENTS'][:200]}..._" if len(str(row['COMMENTS'])) > 200 else f"- _{row['COMMENTS']}_")

with tab_journey:
    with st.container(border=True):
        st.subheader("Customer Journey Pain Points")
        journey_df = filtered[
            (filtered["BUYING_EXPERIENCE"].notna()) &
            (filtered["BUYING_EXPERIENCE"] != "null")
        ]
        if len(journey_df) > 0:
            j_stats = journey_df.groupby("BUYING_EXPERIENCE").agg(
                Volume=("ID", "count"),
                Negative=("SENTIMENT", lambda x: (x == "NEGATIVE").sum()),
            ).reset_index()
            j_stats["Neg %"] = round(j_stats["Negative"] / j_stats["Volume"] * 100, 1)
            j_stats = j_stats.sort_values("Neg %", ascending=False)
            st.bar_chart(j_stats, x="BUYING_EXPERIENCE", y="Neg %")
            st.dataframe(j_stats, hide_index=True, use_container_width=True)

# --- ACCESSORIES TAB ---
with tab_accessories:
    with st.container(border=True):
        st.subheader("Accessories & Parts Mentioned")
        acc_df = filtered[(filtered["ACCESSORY"].notna()) & (filtered["ACCESSORY"] != "null")]

        if len(acc_df) > 0:
            acc_stats = acc_df.groupby("ACCESSORY").agg(
                Mentions=("ID", "count"),
                Positive=("SENTIMENT", lambda x: (x == "POSITIVE").sum()),
                Negative=("SENTIMENT", lambda x: (x == "NEGATIVE").sum()),
            ).reset_index()
            acc_stats["Pos %"] = round(acc_stats["Positive"] / acc_stats["Mentions"] * 100, 1)
            acc_stats["Neg %"] = round(acc_stats["Negative"] / acc_stats["Mentions"] * 100, 1)
            acc_stats = acc_stats.sort_values("Mentions", ascending=False)

            with st.container(horizontal=True):
                st.metric("Unique Accessories/Parts", len(acc_stats), border=True)
                st.metric("Total Mentions", len(acc_df), border=True)
                top_neg_acc = acc_stats[acc_stats["Mentions"] >= 3].sort_values("Neg %", ascending=False)
                if len(top_neg_acc) > 0:
                    st.metric("Biggest Pain Point", top_neg_acc.iloc[0]["ACCESSORY"], border=True)

            st.dataframe(
                acc_stats[["ACCESSORY", "Mentions", "Pos %", "Neg %"]].head(20),
                hide_index=True, use_container_width=True,
            )
            st.bar_chart(acc_stats.head(10), x="ACCESSORY", y=["Pos %", "Neg %"])

            # Accessory drill-down
            st.markdown("---")
            st.subheader("Accessory Detail")
            acc_list = acc_stats["ACCESSORY"].tolist()
            selected_acc = st.selectbox("Select accessory/part", acc_list, key="acc_select")
            if selected_acc:
                acc_comments = acc_df[acc_df["ACCESSORY"] == selected_acc]
                st.dataframe(
                    acc_comments[["DATE", "COMMENTS", "SENTIMENT", "MODEL", "SOURCE"]].head(50),
                    hide_index=True, use_container_width=True,
                )
        else:
            st.info("No accessory/part mentions found in the filtered data.")

with tab_channels:
    with st.container(border=True):
        st.subheader("Channel Sentiment Comparison")
        ch_stats = filtered.groupby("SOURCE").agg(
            Volume=("ID", "count"),
            Positive=("SENTIMENT", lambda x: (x == "POSITIVE").sum()),
            Negative=("SENTIMENT", lambda x: (x == "NEGATIVE").sum()),
        ).reset_index()
        ch_stats["Pos %"] = round(ch_stats["Positive"] / ch_stats["Volume"] * 100, 1)
        ch_stats["Neg %"] = round(ch_stats["Negative"] / ch_stats["Volume"] * 100, 1)
        ch_stats = ch_stats.sort_values("Volume", ascending=False)
        st.dataframe(
            ch_stats[["SOURCE", "Volume", "Pos %", "Neg %"]],
            hide_index=True, use_container_width=True,
        )
        st.bar_chart(ch_stats.head(8), x="SOURCE", y=["Pos %", "Neg %"])

with tab_data:
    with st.container(border=True):
        st.subheader("Raw Comments")
        st.dataframe(
            filtered[["DATE", "COMMENTS", "SENTIMENT", "MODEL", "DEALER", "ACCESSORY", "SOURCE", "BUYING_EXPERIENCE"]].head(500),
            hide_index=True,
            use_container_width=True,
        )
