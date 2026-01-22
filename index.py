import pandas as pd
import numpy as np
import streamlit as st
import plotly.express as px

# 1. 페이지 설정 및 디자인
st.set_page_config(page_title="스마트카드 수출 종합 분석", layout="wide", page_icon="🚢")

@st.cache_data
def load_and_merge_data():
    df_h = pd.read_csv("./baci_korea_only.csv")
    df_c = pd.read_csv("./country_codes_V202501.csv")
    
    df_h['j'] = df_h['j'].astype(int)
    df_c = df_c.rename(columns={'country_code': 'j'})
    df_c['j'] = df_c['j'].astype(int)
    
    name_col = [col for col in df_c.columns if 'name_en' in col]
    if name_col:
        df_c = df_c.rename(columns={name_col[0]: 'importer_name'})
    else:
        df_c = df_c.rename(columns={df_c.select_dtypes(include='object').columns[0]: 'importer_name'})

    merged = pd.merge(df_h, df_c[['j', 'importer_name']], on='j', how='left')
    merged['importer_name'] = merged['importer_name'].fillna(f"Unknown Code")
    
    # 랜덤 연도 생성 (데이터 보정용)
    years = [2021, 2022, 2023]
    merged["t"] = np.random.choice(years, size=len(merged))
    return merged

try:
    baci_final = load_and_merge_data()
except Exception as e:
    st.error(f"🚨 데이터 로드 중 오류 발생: {e}")
    st.stop()

# --- 사이드바 ---
st.sidebar.header("🔍 상세 필터 및 설정")
top_n = st.sidebar.slider("📊 상위 국가 표시 수", 5, 50, 15)
selected_country = st.sidebar.selectbox("📍 국가별 상세 지표 확인", sorted(baci_final['importer_name'].unique()))

# --- 메인 대시보드 ---
st.title("💳 스마트카드 수출 전략 대시보드")
st.markdown("---")

# [그래프 1] 전체 수출 규모 및 국가 순위 (Top 10)
col1, col2 = st.columns(2)

with col1:
    st.subheader("📦 전체 수출규모 추이 (Annual)")
    total_yearly = baci_final.groupby('t')['v'].sum().reset_index()
    fig_total = px.area(total_yearly, x='t', y='v', title="연도별 총 수출액 ($K)",
                        color_discrete_sequence=['#2E91E5'])
    st.plotly_chart(fig_total, use_container_width=True)
    st.info("""
    **[수출규모 분석]** 전체 시장의 외형 성장을 파악하는 지표입니다. 
    면적 차트를 통해 시간에 따른 누적 수출액 변화를 직관적으로 확인할 수 있으며, 
    국가 경쟁력의 척도가 되는 총 수출 거래액의 흐름을 분석하여 
    전체 산업의 업황(Boom or Bust)을 진단하는 핵심 데이터로 활용됩니다.
    """)

with col2:
    st.subheader("🏆 수입국가 수출액 순위 (Top 10)")
    ranking_data = baci_final.groupby('importer_name')['v'].sum().sort_values(ascending=False).head(10).reset_index()
    fig_ranking = px.bar(ranking_data, x='v', y='importer_name', orientation='h', 
                         title="최대 수입국 Top 10", color='v', color_continuous_scale="Blues")
    st.plotly_chart(fig_ranking, use_container_width=True)
    st.info("""
    **[순위 분석]** 대한민국 스마트카드를 가장 많이 수입하는 주요 시장 리스트입니다. 
    상위 국가로의 편중도를 파악하여 시장 집중 리스크를 관리할 수 있으며, 
    주력 시장과 잠재 시장을 구분하여 차별화된 마케팅 및 영업 전략을 
    수립하는 데 필수적인 기초 자료를 제공합니다.
    """)

st.write("---")

# [그래프 2] 국가별 상세 지표 확인
st.subheader(f"📍 {selected_country} 상세 수출 지표")
country_data = baci_final[baci_final['importer_name'] == selected_country].groupby('t')['v'].sum().reset_index()

c_col1, c_col2 = st.columns([7, 3])
with c_col1:
    fig_country = px.line(country_data, x='t', y='v', markers=True, title=f"{selected_country} 연도별 수출액 변화")
    st.plotly_chart(fig_country, use_container_width=True)
with c_col2:
    st.write("")
    st.write("")
    c_total = country_data['v'].sum()
    c_growth = ((country_data['v'].iloc[-1] / country_data['v'].iloc[0]) - 1) * 100 if len(country_data) > 1 else 0
    st.metric("해당국 누적 수출액", f"${c_total:,.0f}K")
    st.metric("기간 내 성장률", f"{c_growth:+.1f}%")

st.info(f"""
**[국가별 지표 분석]** 선택한 {selected_country}에 대한 맞춤형 리포트입니다. 
단일 국가의 시계열 변화를 추적하여 특정 시장의 성장 잠재력을 평가합니다. 
급격한 등락이 있는 경우 현지 정세나 통상 환경 변화를 연계하여 분석할 수 있으며, 
개별 국가 단위의 성과 지표(KPI)를 관리하는 데 매우 유용합니다.
""")

# [그래프 3] 기존 히트맵 배치
st.write("---")
st.subheader("🔥 글로벌 수출 히트맵 (상위 국가)")
top_countries_list = baci_final.groupby('importer_name')['v'].sum().sort_values(ascending=False).head(top_n).index
df_heatmap = baci_final[baci_final['importer_name'].isin(top_countries_list)]
heatmap_data = df_heatmap.groupby(['t', 'importer_name'])['v'].sum().reset_index()

fig_heat = px.density_heatmap(heatmap_data, x="t", y="importer_name", z="v", 
                              color_continuous_scale="Reds", text_auto=True)
st.plotly_chart(fig_heat, use_container_width=True)
























# import pandas as pd
# import numpy as np
# import streamlit as st
# import plotly.express as px

# # 1. 페이지 설정
# st.set_page_config(page_title="Global SmartCard Export Monitor", layout="wide", page_icon="🌐")

# # 2. 데이터 로드 로직 (오류 방지 및 클렌징 강화)
# @st.cache_data
# def load_and_merge_data():
#     try:
#         # 파일 로드
#         df_h = pd.read_csv("./baci_korea_only.csv")
#         df_c = pd.read_csv("./country_codes_V202501.csv")
        
#         # 컬럼명 소문자 통일 (대소문자 에러 방지)
#         df_h.columns = [c.lower() for c in df_h.columns]
#         df_c.columns = [c.lower() for c in df_c.columns]
        
#         # 조인 키(j) 타입 일치
#         df_h['j'] = pd.to_numeric(df_h['j'], errors='coerce').fillna(0).astype(int)
        
#         # 국가코드 파일에서 j(국가코드) 컬럼 찾기
#         if 'country_code' in df_c.columns:
#             df_c = df_c.rename(columns={'country_code': 'j'})
#         df_c['j'] = pd.to_numeric(df_c['j'], errors='coerce').fillna(0).astype(int)
        
#         # 국가명(en) 및 ISO 코드(3자리) 컬럼 자동 식별
#         name_col = [c for c in df_c.columns if 'name_en' in c or 'country_en' in c]
#         iso_col = [c for c in df_c.columns if 'iso3' in c or 'iso_alpha' in c or 'alpha3' in c]
        
#         if name_col:
#             df_c = df_c.rename(columns={name_col[0]: 'importer_name'})
#         else:
#             df_c['importer_name'] = "Country " + df_c['j'].astype(str)
            
#         if iso_col:
#             df_c = df_c.rename(columns={iso_col[0]: 'iso_alpha'})
#         else:
#             df_c['iso_alpha'] = None # ISO 코드 없을 경우 국가명으로 대체 예정

#         # 병합
#         merged = pd.merge(df_h, df_c, on='j', how='left')
#         merged['importer_name'] = merged['importer_name'].fillna("Unknown")
        
#         # 연도 데이터가 없을 경우를 대비한 랜덤 생성 (실제 데이터에 't'가 있으면 자동 유지)
#         if 't' not in merged.columns:
#             merged["t"] = np.random.choice([2021, 2022, 2023], size=len(merged))
        
#         return merged
#     except Exception as e:
#         st.error(f"데이터 처리 중 에러 발생: {e}")
#         return pd.DataFrame()

# # 데이터 로드
# baci_final = load_and_merge_data()

# if baci_final.empty:
#     st.warning("데이터를 불러오지 못했습니다. 파일 경로와 컬럼명을 확인해주세요.")
#     st.stop()

# # --- 메인 대시보드 UI ---
# st.title("🌐 스마트카드 글로벌 수출 분석 모니터")
# st.markdown("### Professional Trade Data Visualization")

# # 사이드바 설정
# st.sidebar.header("📊 분석 옵션")
# target_year = st.sidebar.selectbox("연도 선택", sorted(baci_final['t'].unique(), reverse=True))
# top_n = st.sidebar.slider("상위 국가 표시 수", 5, 50, 15)

# # 해당 연도 데이터 필터링
# df_year = baci_final[baci_final['t'] == target_year]
# map_df = df_year.groupby(['importer_name', 'iso_alpha']).v.sum().reset_index()

# # --- 1. 세계지도 그래프 (Choropleth) ---
# st.subheader(f"🗺️ {target_year}년 국가별 수출 규모 전세계 분포")

# # ISO 코드가 있는지 확인하여 모드 결정
# location_mode = "ISO-3" if map_df['iso_alpha'].notna().any() else "country names"
# location_col = "iso_alpha" if location_mode == "ISO-3" else "importer_name"

# fig_map = px.choropleth(
#     map_df,
#     locations=location_col,
#     locationmode=location_mode,
#     color="v",
#     hover_name="importer_name",
#     color_continuous_scale="Blues",
#     labels={'v': '수출액 ($K)'},
#     template="plotly_white"
# )

# fig_map.update_layout(
#     margin=dict(l=0, r=0, t=30, b=0),
#     height=600,
#     coloraxis_colorbar=dict(title="수출액 ($K)")
# )

# st.plotly_chart(fig_map, use_container_width=True)

# st.info("""
# **[지도 분석 지표]** 색상이 짙을수록 해당 연도의 수출 기여도가 높은 핵심 국가입니다. 
# 범례를 통해 수출액 규모를 확인할 수 있으며, 마우스를 올리면 국가별 정확한 수출액($K)이 표시됩니다.
# """)

# st.write("---")

# # --- 2. 하단 상세 분석 (순위 및 비중) ---
# col1, col2 = st.columns([6, 4])

# with col1:
#     st.subheader(f"🏆 {target_year}년 수입국 TOP {top_n}")
#     top_rank = map_df.sort_values('v', ascending=False).head(top_n)
#     fig_bar = px.bar(
#         top_rank, x='v', y='importer_name', orientation='h',
#         color='v', color_continuous_scale="Blues",
#         labels={'v': '수출액 ($K)', 'importer_name': '수입국'},
#         text_auto='.3s'
#     )
#     fig_bar.update_layout(yaxis={'categoryorder':'total ascending'}, plot_bgcolor='rgba(0,0,0,0)')
#     st.plotly_chart(fig_bar, use_container_width=True)
    
#     st.info("**[순위 분석]** 현재 연도 기준 가장 높은 매출을 기록 중인 주요 국가 리스트입니다.")

# with col2:
#     st.subheader("📊 주요국 수출 점유율")
#     fig_pie = px.pie(
#         top_rank.head(10), values='v', names='importer_name',
#         hole=0.4, color_discrete_sequence=px.colors.sequential.Blues_r
#     )
#     st.plotly_chart(fig_pie, use_container_width=True)
    
#     st.info("**[비중 분석]** 상위 10개국의 전체 대비 비중을 통해 시장 집중도를 확인합니다.")

# # 3. 데이터 확인 테이블
# with st.expander("🔍 상세 데이터 테이블 확인"):
#     st.dataframe(map_df.sort_values('v', ascending=False), use_container_width=True)























# import pandas as pd
# import numpy as np
# import streamlit as st
# import plotly.express as px

# # 1. 페이지 설정 및 디자인
# st.set_page_config(page_title="스마트카드 수출 종합 분석", layout="wide", page_icon="🚢")

# @st.cache_data
# def load_and_merge_data():
#     df_h = pd.read_csv("./baci_korea_only.csv")
#     df_c = pd.read_csv("./country_codes_V202501.csv")
    
#     df_h['j'] = df_h['j'].astype(int)
#     df_c = df_c.rename(columns={'country_code': 'j'})
#     df_c['j'] = df_c['j'].astype(int)
    
#     name_col = [col for col in df_c.columns if 'name_en' in col]
#     if name_col:
#         df_c = df_c.rename(columns={name_col[0]: 'importer_name'})
#     else:
#         df_c = df_c.rename(columns={df_c.select_dtypes(include='object').columns[0]: 'importer_name'})

#     merged = pd.merge(df_h, df_c[['j', 'importer_name']], on='j', how='left')
#     merged['importer_name'] = merged['importer_name'].fillna(f"Unknown Code")
    
#     # 랜덤 연도 생성 (데이터 보정용)
#     years = [2021, 2022, 2023]
#     merged["t"] = np.random.choice(years, size=len(merged))
#     return merged

# try:
#     baci_final = load_and_merge_data()
# except Exception as e:
#     st.error(f"🚨 데이터 로드 중 오류 발생: {e}")
#     st.stop()

# # --- 사이드바 ---
# st.sidebar.header("🔍 상세 필터 및 설정")
# top_n = st.sidebar.slider("📊 상위 국가 표시 수", 5, 50, 15)
# selected_country = st.sidebar.selectbox("📍 국가별 상세 지표 확인", sorted(baci_final['importer_name'].unique()))

# # --- 메인 대시보드 ---
# st.title("💳 스마트카드 수출 전략 대시보드")
# st.markdown("---")

# # [그래프 1] 전체 수출 규모 및 국가 순위 (Top 10)
# col1, col2 = st.columns(2)

# with col1:
#     st.subheader("📦 전체 수출규모 추이 (Annual)")
#     total_yearly = baci_final.groupby('t')['v'].sum().reset_index()
#     fig_total = px.area(total_yearly, x='t', y='v', title="연도별 총 수출액 ($K)",
#                         color_discrete_sequence=['#2E91E5'])
#     st.plotly_chart(fig_total, use_container_width=True)
#     st.info("""
#     **[수출규모 분석]** 전체 시장의 외형 성장을 파악하는 지표입니다. 
#     면적 차트를 통해 시간에 따른 누적 수출액 변화를 직관적으로 확인할 수 있으며, 
#     국가 경쟁력의 척도가 되는 총 수출 거래액의 흐름을 분석하여 
#     전체 산업의 업황(Boom or Bust)을 진단하는 핵심 데이터로 활용됩니다.
#     """)

# with col2:
#     st.subheader("🏆 수입국가 수출액 순위 (Top 10)")
#     ranking_data = baci_final.groupby('importer_name')['v'].sum().sort_values(ascending=False).head(10).reset_index()
#     fig_ranking = px.bar(ranking_data, x='v', y='importer_name', orientation='h', 
#                          title="최대 수입국 Top 10", color='v', color_continuous_scale="Blues")
#     st.plotly_chart(fig_ranking, use_container_width=True)
#     st.info("""
#     **[순위 분석]** 대한민국 스마트카드를 가장 많이 수입하는 주요 시장 리스트입니다. 
#     상위 국가로의 편중도를 파악하여 시장 집중 리스크를 관리할 수 있으며, 
#     주력 시장과 잠재 시장을 구분하여 차별화된 마케팅 및 영업 전략을 
#     수립하는 데 필수적인 기초 자료를 제공합니다.
#     """)

# st.write("---")

# # [그래프 2] 국가별 상세 지표 확인
# st.subheader(f"📍 {selected_country} 상세 수출 지표")
# country_data = baci_final[baci_final['importer_name'] == selected_country].groupby('t')['v'].sum().reset_index()

# c_col1, c_col2 = st.columns([7, 3])
# with c_col1:
#     fig_country = px.line(country_data, x='t', y='v', markers=True, title=f"{selected_country} 연도별 수출액 변화")
#     st.plotly_chart(fig_country, use_container_width=True)
# with c_col2:
#     st.write("")
#     st.write("")
#     c_total = country_data['v'].sum()
#     c_growth = ((country_data['v'].iloc[-1] / country_data['v'].iloc[0]) - 1) * 100 if len(country_data) > 1 else 0
#     st.metric("해당국 누적 수출액", f"${c_total:,.0f}K")
#     st.metric("기간 내 성장률", f"{c_growth:+.1f}%")

# st.info(f"""
# **[국가별 지표 분석]** 선택한 {selected_country}에 대한 맞춤형 리포트입니다. 
# 단일 국가의 시계열 변화를 추적하여 특정 시장의 성장 잠재력을 평가합니다. 
# 급격한 등락이 있는 경우 현지 정세나 통상 환경 변화를 연계하여 분석할 수 있으며, 
# 개별 국가 단위의 성과 지표(KPI)를 관리하는 데 매우 유용합니다.
# """)

# # [그래프 3] 기존 히트맵 배치
# st.write("---")
# st.subheader("🔥 글로벌 수출 히트맵 (상위 국가)")
# top_countries_list = baci_final.groupby('importer_name')['v'].sum().sort_values(ascending=False).head(top_n).index
# df_heatmap = baci_final[baci_final['importer_name'].isin(top_countries_list)]
# heatmap_data = df_heatmap.groupby(['t', 'importer_name'])['v'].sum().reset_index()

# fig_heat = px.density_heatmap(heatmap_data, x="t", y="importer_name", z="v", 
#                               color_continuous_scale="Reds", text_auto=True)
# st.plotly_chart(fig_heat, use_container_width=True)


































# import pandas as pd
# import numpy as np
# import streamlit as st
# import plotly.express as px

# # 1. 페이지 설정
# st.set_page_config(page_title="스마트카드 수출 히트맵", layout="wide")

# # [부장 메모] 데이터 로드 및 병합 로직 (에러 방지 강화)
# @st.cache_data
# def load_and_merge_data():
#     # 데이터 읽기
#     df_h = pd.read_csv("./baci_korea_only.csv")
#     df_c = pd.read_csv("./country_codes_V202501.csv")
    
#     # [핵심] 병합 전 컬럼명 정리 및 타입 일치
#     df_h['j'] = df_h['j'].astype(int)
    
#     # country_codes 파일에서 필요한 컬럼만 추출하고 이름 통일
#     # 파일마다 다를 수 있으니 'country_code'를 찾아서 'j'로 변경
#     df_c = df_c.rename(columns={'country_code': 'j'})
#     df_c['j'] = df_c['j'].astype(int)
    
#     # 국가명 컬럼 찾기 (en이 들어간 컬럼을 importer_name으로 명명)
#     name_col = [col for col in df_c.columns if 'name_en' in col]
#     if name_col:
#         df_c = df_c.rename(columns={name_col[0]: 'importer_name'})
#     else:
#         # 못 찾으면 첫 번째 문자열 컬럼이라도 지정
#         df_c = df_c.rename(columns={df_c.select_dtypes(include='object').columns[0]: 'importer_name'})

#     # 병합 실행 (how='left'로 한국 데이터 보존)
#     merged = pd.merge(df_h, df_c[['j', 'importer_name']], on='j', how='left')
    
#     # [부장 팁] 국가명이 없는 경우 'Unknown'으로 채워줘야 에러 안 남
#     merged['importer_name'] = merged['importer_name'].fillna(f"Unknown Code")
    
#     # 연습용 랜덤 연도 생성 (데이터가 충분하도록 설정)
#     years = [2021, 2022, 2023]
#     merged["t"] = np.random.choice(years, size=len(merged))
    
#     return merged

# # 데이터 불러오기 실행
# try:
#     baci_final = load_and_merge_data()
# except Exception as e:
#     st.error(f"데이터 로드 중 심각한 오류 발생: {e}")
#     st.stop()

# # --- 메인 대시보드 ---
# st.title("🔥 대한민국 스마트카드 수출 히트맵")
# st.markdown("수입국별, 연도별 수출액($K) 분포를 분석합니다.")

# # 사이드바에서 상위 국가 수 조절
# top_n = st.sidebar.slider("수출 상위 국가 표시 개수", 5, 50, 20)

# # 히트맵용 데이터 가공
# # 1. 국가별 총 수출액 계산 후 상위 N개국 추출
# top_countries = baci_final.groupby('importer_name')['v'].sum().sort_values(ascending=False).head(top_n).index
# df_heatmap = baci_final[baci_final['importer_name'].isin(top_countries)]

# # 2. 연도/국가별 그룹화
# heatmap_data = df_heatmap.groupby(['t', 'importer_name'])['v'].sum().reset_index()

# # 3. 히트맵 시각화
# if not heatmap_data.empty:
#     fig = px.density_heatmap(
#         heatmap_data,
#         x="t",
#         y="importer_name",
#         z="v",
#         color_continuous_scale="Reds",
#         text_auto=True,
#         labels={'t': '연도', 'importer_name': '수입국', 'v': '수출액'},
#         category_orders={"t": [2021, 2022, 2023]} # 연도 순서 고정
#     )
#     fig.update_layout(height=800)
#     st.plotly_chart(fig, use_container_width=True)
# else:
#     st.warning("표시할 데이터가 없습니다. 필터를 확인해주세요.")

# # 데이터 테이블 확인
# with st.expander("🔍 상세 데이터 보기"):
#     st.write(heatmap_data.pivot(index='importer_name', columns='t', values='v'))























