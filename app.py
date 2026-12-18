"""Dashboard analisis nilai rapor.

Sumber data: database "Nilai Raport" di Notion, diekspor ke
data/nilai_raport.json. Notion tetap menjadi sumber utama; file JSON
hanya salinan statis untuk dibaca dashboard.
"""

import json
from collections.abc import Mapping
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

DATA_PATH = Path(__file__).parent / "data" / "nilai_raport.json"

INK = "#1F2A24"
PAPER = "#F7F3EC"
GREEN = "#2F5D50"
AMBER = "#C08A2D"
BLUE = "#3E6A8E"
MUTED = "#8A8175"

CATEGORY_COLORS = {"Umum": GREEN, "Both": AMBER, "C3 / Keahlian": BLUE}
CATEGORY_ORDER = ["Umum", "Both", "C3 / Keahlian"]

st.set_page_config(page_title="Rapor Dashboard", layout="wide")

st.markdown(
    """
    <style>
      h1, h2, h3 {
        font-family: "Iowan Old Style", "Palatino Linotype", Palatino, Georgia, serif;
        letter-spacing: -0.01em;
      }
      .block-container { max-width: 1180px; padding-top: 4.2rem; }
      [data-testid="stMetricValue"] { font-family: Georgia, serif; color: #2F5D50; }
      [data-testid="stMetricLabel"] {
        text-transform: uppercase;
        letter-spacing: .07em;
        font-size: .72rem;
      }
      .eyebrow {
        text-transform: uppercase;
        letter-spacing: .14em;
        font-size: .72rem;
        color: #8A8175;
        margin-bottom: .2rem;
      }
      .subtitle { color: #6B6459; font-size: .95rem; margin-top: -.35rem; }
      hr { border-color: rgba(31, 42, 36, .12); }
    </style>
    """,
    unsafe_allow_html=True,
)


REQUIRED_KEYS = ("source", "semesters", "rows")


def _payload_from_secrets():
    try:
        raw = st.secrets.get("NILAI_RAPORT_JSON")
    except Exception:
        return None
    if isinstance(raw, Mapping):
        return raw
    if isinstance(raw, str) and raw.strip():
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return None
    return None


@st.cache_data
def load_payload():
    if DATA_PATH.exists():
        try:
            return json.loads(DATA_PATH.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            st.error(f"File data/nilai_raport.json tidak valid: {exc}")
            st.stop()
    payload = _payload_from_secrets()
    if not isinstance(payload, Mapping) or any(k not in payload for k in REQUIRED_KEYS):
        st.error(
            "Data nilai tidak ditemukan. Isi secret NILAI_RAPORT_JSON dengan "
            "seluruh isi data/nilai_raport.json, dibungkus seperti ini:\n\n"
            "NILAI_RAPORT_JSON = '''\n{ ... }\n'''\n\n"
            "lalu reboot app. Untuk lokal, letakkan nilai_raport.json di folder data/."
        )
        st.stop()
    return payload


def build_frame(rows, semesters):
    records = []
    for row in rows:
        subject = (row.get("subject") or "").strip()
        if not subject:
            # Notion menyimpan satu baris kosong tanpa nama mapel; dashboard mengabaikannya.
            continue
        records.append(
            {
                "Mapel": subject,
                "Kategori": row.get("category") or "Tanpa kategori",
                **{sem: row.get("grades", {}).get(sem) for sem in semesters},
            }
        )
    return pd.DataFrame(records, columns=["Mapel", "Kategori", *semesters])


def style_fig(fig, height=380, legend=False):
    fig.update_layout(
        height=height,
        margin=dict(l=8, r=8, t=46, b=8),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color=INK, size=13),
        title_font=dict(family="Georgia, serif", size=16, color=INK),
        showlegend=legend,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
        hoverlabel=dict(bgcolor=PAPER, bordercolor=INK, font_color=INK),
    )
    fig.update_xaxes(
        showgrid=False,
        linecolor="rgba(31,42,36,.18)",
        tickcolor="rgba(31,42,36,.18)",
    )
    fig.update_yaxes(
        gridcolor="rgba(31,42,36,.08)",
        zeroline=False,
        linecolor="rgba(31,42,36,.18)",
    )
    return fig


def mean_of(values):
    valid = [v for v in values if pd.notna(v)]
    return sum(valid) / len(valid) if valid else float("nan")


payload = load_payload()
semesters = payload["semesters"]
df = build_frame(payload["rows"], semesters)
if df.empty:
    st.warning("Belum ada mapel di data nilai.")
    st.stop()
available_semesters = [sem for sem in semesters if df[sem].notna().any()]

# ---------------------------------------------------------------- filter
with st.sidebar:
    st.markdown("### Filter")
    picked_categories = st.multiselect(
        "Kategori", CATEGORY_ORDER, default=CATEGORY_ORDER
    )
    picked_semesters = st.multiselect(
        "Semester", available_semesters, default=available_semesters
    )
    query = st.text_input("Cari mapel", placeholder="mis. Matematika")
    st.divider()
    st.caption(
        "Sumber: database “Nilai Raport” di Notion. Notion tetap sumber utama, "
        "dashboard hanya membaca salinan statis."
    )

view = df[
    df["Kategori"].isin(picked_categories)
    & df["Mapel"].str.contains(query, case=False, regex=False)
].copy()
active_semesters = picked_semesters

if not active_semesters:
    st.info("Pilih minimal satu semester di sidebar.")
    st.stop()
if view.empty:
    st.warning("Tidak ada mapel yang cocok dengan filter.")
    st.stop()

long = (
    view.melt(
        id_vars=["Mapel", "Kategori"],
        value_vars=active_semesters,
        var_name="Semester",
        value_name="Nilai",
    )
    .dropna(subset=["Nilai"])
)

grades = view.set_index("Mapel")[active_semesters]
flat = grades.stack()
per_subject_avg = grades.mean(axis=1, skipna=True)
strongest = per_subject_avg.idxmax()
weakest = per_subject_avg.idxmin()
overall_avg = flat.mean()

# ---------------------------------------------------------------- header
st.markdown('<div class="eyebrow">Rapor · Analisis Nilai</div>', unsafe_allow_html=True)
st.title("Perjalanan nilai per semester")
st.markdown(
    f'<div class="subtitle">Salinan Notion per {payload["source"]["exported_at"]} · '
    f"{len(df)} mapel · {int(grades.notna().sum().sum())} nilai tercatat</div>",
    unsafe_allow_html=True,
)

c1, c2, c3, c4 = st.columns(4)
c1.metric("Rata-rata keseluruhan", f"{overall_avg:.1f}")
c2.metric("Nilai tertinggi", f"{flat.max():.0f}")
c3.metric("Terkuat", f"{per_subject_avg[strongest]:.1f}")
c3.caption(strongest)
c4.metric("Terlemah", f"{per_subject_avg[weakest]:.1f}")
c4.caption(weakest)

# ---------------------------------------------------------------- tren
st.divider()
st.subheader("Tren rata-rata per semester")

sem_stats = (
    long.groupby("Semester")["Nilai"]
    .agg(Rata_rata="mean", Mapel="count")
    .reindex(active_semesters)
    .dropna(how="all")
)

left, right = st.columns([2.2, 1])
with left:
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=sem_stats.index,
            y=sem_stats["Rata_rata"],
            mode="lines+markers+text",
            text=[s.lower() for s in sem_stats.index],
            textposition="top center",
            customdata=sem_stats["Mapel"].astype(int),
            line=dict(color=GREEN, width=2.5),
            marker=dict(size=9, color=GREEN),
            hovertemplate="%{x}: rata-rata %{y:.1f} · %{customdata} mapel<extra></extra>",
        )
    )
    fig.add_hline(
        y=overall_avg,
        line_dash="dot",
        line_color=MUTED,
        annotation_text=f"rata-rata semua {overall_avg:.1f}",
        annotation_position="bottom right",
        annotation_font_color=MUTED,
    )
    lo = max(0, sem_stats["Rata_rata"].min() - 4)
    hi = min(100, sem_stats["Rata_rata"].max() + 4)
    fig.update_yaxes(range=[lo, hi])
    st.plotly_chart(style_fig(fig))

with right:
    st.markdown("**Ringkasan semester**")
    ringkasan = pd.DataFrame(
        {
            "Rata-rata": sem_stats["Rata_rata"].round(1),
            "Mapel": sem_stats["Mapel"].astype(int),
        }
    )
    st.dataframe(
        ringkasan,
        column_config={
            "Rata-rata": st.column_config.NumberColumn(format="%.1f", width="small"),
            "Mapel": st.column_config.NumberColumn(width="small"),
        },
    )
    st.caption("Tiap semester bisa punya mapel yang berbeda; arahkan kursor ke titik untuk melihat jumlah mapel yang dinilai. Rata-rata bisa bergerak karena komposisinya, bukan hanya karena nilainya.")

# ---------------------------------------------------------------- kategori
st.divider()
st.subheader("Umum vs keahlian")

cat_sem = long.pivot_table(
    index="Semester", columns="Kategori", values="Nilai", aggfunc="mean"
).reindex(active_semesters)

fig = go.Figure()
for category in [c for c in CATEGORY_ORDER if c in cat_sem.columns]:
    fig.add_trace(
        go.Bar(
            name=category,
            x=cat_sem.index,
            y=cat_sem[category],
            marker_color=CATEGORY_COLORS.get(category, MUTED),
            hovertemplate="%{x} · " + category + ": %{y:.1f}<extra></extra>",
        )
    )
fig.update_layout(barmode="group")
fig.update_yaxes(range=[0, 100])
st.plotly_chart(style_fig(fig, legend=True))

cat_overall = (
    view.melt(id_vars=["Mapel", "Kategori"], value_vars=active_semesters, value_name="Nilai")
    .dropna(subset=["Nilai"])
    .groupby("Kategori")["Nilai"]
    .agg(Rata_rata="mean", Mapel="count")
    .round(1)
    .reindex([c for c in CATEGORY_ORDER if c in view["Kategori"].unique()])
)
st.caption(
    " · ".join(f"{name}: {row.Rata_rata:.1f} ({int(row.Mapel)} nilai)" for name, row in cat_overall.iterrows())
)

# ---------------------------------------------------------------- ranking + perubahan
st.divider()
st.subheader("Peringkat dan perubahan")

left, right = st.columns([1.6, 1])
with left:
    ranked = per_subject_avg.sort_values()
    category_by_subject = view.set_index("Mapel")["Kategori"]
    colors = [CATEGORY_COLORS.get(category_by_subject[m], MUTED) for m in ranked.index]
    fig = go.Figure(
        go.Bar(
            x=ranked.values,
            y=ranked.index,
            orientation="h",
            marker_color=colors,
            text=[f"{v:.1f}" for v in ranked.values],
            textposition="outside",
            hovertemplate="%{y}: %{x:.1f}<extra></extra>",
        )
    )
    fig.update_xaxes(range=[0, 105])
    st.plotly_chart(
        style_fig(fig, height=max(340, 26 * len(ranked) + 90)),
    )

with right:
    st.markdown("**Nilai pertama → terakhir**")
    shifts = []
    for subject, row in view.set_index("Mapel")[active_semesters].iterrows():
        valid = row.dropna()
        if len(valid) >= 2:
            shifts.append(
                {
                    "Mapel": subject,
                    "Dari": f"{valid.iloc[0]:.0f} ({valid.index[0]})",
                    "Ke": f"{valid.iloc[-1]:.0f} ({valid.index[-1]})",
                    "Delta": valid.iloc[-1] - valid.iloc[0],
                }
            )
    shift_df = pd.DataFrame(shifts)
    if shift_df.empty:
        st.caption("Belum ada mapel dengan nilai di dua semester atau lebih.")
    else:
        up = shift_df.sort_values("Delta", ascending=False).head(3)
        down = shift_df.sort_values("Delta").head(3)
        st.markdown("Naik paling banyak")
        st.dataframe(up.drop(columns="Delta"), hide_index=True)
        st.markdown("Turun paling banyak")
        st.dataframe(down.drop(columns="Delta"), hide_index=True)
        st.caption("Dibandingkan antar semester yang tersedia; tidak semua mapel muncul di semua semester.")

# ---------------------------------------------------------------- heatmap
st.divider()
st.subheader("Peta nilai")

heat = view.set_index("Mapel")[active_semesters].loc[per_subject_avg.sort_values(ascending=False).index]
z = heat.values
z_flat = [v for row in z for v in row if pd.notna(v)]
text = [["" if pd.isna(v) else f"{v:.0f}" for v in row] for row in z]
fig = go.Figure(
    go.Heatmap(
        z=z,
        x=active_semesters,
        y=list(heat.index),
        text=text,
        texttemplate="%{text}",
        colorscale=[[0, "#EFE8DC"], [1, GREEN]],
        zmin=min(z_flat) // 5 * 5 if z_flat else 0,
        zmax=100,
        xgap=3,
        ygap=3,
        showscale=False,
        hovertemplate="%{y} · %{x}: %{z}<extra></extra>",
    )
)
fig.update_yaxes(autorange="reversed")
st.plotly_chart(
    style_fig(fig, height=max(420, 24 * len(heat) + 110)),
)
st.caption("Sel kosong berarti belum ada nilai di semester itu.")

# ---------------------------------------------------------------- tabel
st.divider()
st.subheader("Tabel lengkap")

table = view.copy()
for sem in active_semesters:
    table[sem] = table[sem].astype("Int64")
table["Rata-rata"] = table["Mapel"].map(per_subject_avg).round(1)

trend_labels = []
for _, row in view.set_index("Mapel")[active_semesters].iterrows():
    valid = row.dropna()
    if len(valid) < 2:
        trend_labels.append("Data terbatas")
    else:
        delta = valid.iloc[-1] - valid.iloc[0]
        if delta > 1:
            trend_labels.append(f"Naik +{delta:.0f}")
        elif delta < -1:
            trend_labels.append(f"Turun {delta:.0f}")
        else:
            trend_labels.append("Stabil")
table["Tren"] = trend_labels
table = table.sort_values("Rata-rata", ascending=False)

st.dataframe(
    table,
    hide_index=True,
    column_config={
        "Mapel": st.column_config.TextColumn("Mapel"),
        "Kategori": st.column_config.TextColumn("Kategori"),
        **{
            sem: st.column_config.NumberColumn(sem, format="%d")
            for sem in active_semesters
        },
        "Rata-rata": st.column_config.NumberColumn("Rata-rata", format="%.1f"),
        "Tren": st.column_config.TextColumn("Tren"),
    },
)
st.download_button(
    "Unduh CSV",
    table.to_csv(index=False).encode("utf-8"),
    "nilai_raport.csv",
    "text/csv",
)

with st.expander("Sumber data dan cara memperbarui"):
    src = payload["source"]
    st.markdown(
        f"""
Database **{src["name"]}** di Notion: {src["notion_database_url"]}

- Diekspor {src["exported_at"]} lewat {src["exported_via"]}.
- Notion tetap sumber utama. File `data/nilai_raport.json` hanya salinan statis.
- Sel kosong sengaja dibiarkan kosong: tiap semester bisa punya mapel yang berbeda.
- Baris kosong tanpa nama mapel di Notion ikut tersimpan di JSON tetapi diabaikan dashboard.
- Untuk memperbarui: ekspor ulang database lewat MCP Notion, lalu timpa isi `data/nilai_raport.json`.
"""
    )
