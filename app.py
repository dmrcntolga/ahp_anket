import streamlit as st
import numpy as np
import pandas as pd
import itertools

# --- 1. Sayfa Ayarı ---
st.set_page_config(page_title="AHP Anketi", layout="wide")

# --- 2. CSS İle Sıkıştırma (Space Saving) ---
st.markdown("""
    <style>
    /* Radio Button Kapsayıcısı - Asla Alt Satıra İnme */
    div.row-widget.stRadio > div {
        flex-direction: row;
        flex-wrap: nowrap !important;
        justify_content: center;
        align-items: center;
        width: 100%;
    }
    
    /* Yuvarlak Buton ve Etiketi - Çok Kompakt */
    div.row-widget.stRadio > div > label {
        background-color: #f8f9fa;
        padding: 4px 0px; /* Yanlardan boşluğu sıfırladık */
        width: 32px;      /* Sabit genişlik verdik */
        height: 32px;     /* Kare görünüm */
        display: flex;
        justify_content: center;
        align-items: center;
        margin: 0 1px;    /* Butonlar arası minik boşluk */
        border: 1px solid #dee2e6;
        border-radius: 4px;
        cursor: pointer;
        font-size: 13px;  /* Okunabilir en küçük boy */
        font-weight: bold;
    }

    div.row-widget.stRadio > div > label:hover {
        background-color: #e2e6ea;
        border-color: #adb5bd;
    }
    
    /* Seçili Olanın Rengi (Kırmızımsı) */
    div.row-widget.stRadio > div > label[data-baseweb="radio"] {
        background-color: #ff4b4b; 
        color: white;
        border-color: #ff4b4b;
    }
    
    /* Yanlardaki Kriter İsim Kutuları */
    .kriter-box {
        background-color: #262730;
        color: white;
        padding: 10px 5px;
        border-radius: 6px;
        text-align: center;
        font-size: 14px;
        font-weight: 500;
        height: 100%;
        display: flex;
        align-items: center;
        justify_content: center;
        line-height: 1.2;
    }
    </style>
""", unsafe_allow_html=True)

st.title("Taşınmaz Değeri Belirleme - İkili Karşılaştırma Anketi")
st.write("Lütfen kriterler arasındaki önem derecesini, ilgili rakama tıklayarak belirleyiniz.")
st.write("---")

# --- Kriterler ---
kriterler = [
    "Hale Uzaklık", 
    "Kat Konumu", 
    "Oda Sayısı", 
    "Kullanım Alanı", 
    "Cephe Sayısı", 
    "Cephe Yönü"
]

# --- ZEKİ SEÇENEK LİSTESİ ---
# Streamlit aynı isme izin vermediği için arkada kod kullanıyoruz (9-L, 9-R gibi).
# Ancak "format_func" ile ekranda sadece rakam göstereceğiz.
options_values = [
    "9-L", "8-L", "7-L", "6-L", "5-L", "4-L", "3-L", "2-L", 
    "1", 
    "2-R", "3-R", "4-R", "5-R", "6-R", "7-R", "8-R", "9-R"
]

# Ekranda görünecek hali (L ve R harflerini siliyoruz)
def format_option(option):
    return option.replace("-L", "").replace("-R", "")

# --- Form Alanı ---
with st.form("ahp_compact_form"):
    
    comparisons = {} 
    pairs = list(itertools.combinations(kriterler, 2))
    
    for i, (k1, k2) in enumerate(pairs):
        
        # SÜTUN AYARI: Ortaya devasa yer (10 birim) ayırdık
        c1, c2, c3 = st.columns([1.5, 10, 1.5], gap="small")
        
        with c1:
            st.markdown(f'<div class="kriter-box">{k1}</div>', unsafe_allow_html=True)
            
        with c2:
            # format_func parametresi sihrin olduğu yerdir
            choice = st.radio(
                f"{k1}-{k2}", 
                options=options_values,     # Arkadaki gerçek değerler
                format_func=format_option,  # Ekranda görünen değerler (Sadece rakam)
                index=8,                    # Varsayılan "1"
                horizontal=True,
                label_visibility="collapsed",
                key=f"radio_{i}"
            )
            
        with c3:
            st.markdown(f'<div class="kriter-box">{k2}</div>', unsafe_allow_html=True)
            
        st.write("") 
        st.divider()

    submitted = st.form_submit_button("Analizi Tamamla")

# --- Hesaplama Motoru ---
if submitted:
    st.subheader("📊 Analiz Sonuçları")
    n = len(kriterler)
    matrix = np.ones((n, n))
    
    for (k1, k2), pair_idx in zip(pairs, range(len(pairs))):
        val_str = st.session_state[f"radio_{pair_idx}"]
        
        # Seçilen değerin sayısal karşılığını bulma
        # Örnek: "9-L" -> 9, "9-R" -> 1/9
        
        if val_str == "1":
            ahp_val = 1.0
        else:
            number = float(val_str.split("-")[0]) # "9-L" içinden 9'u al
            direction = val_str.split("-")[1]     # "L" veya "R"
            
            if direction == "L": # Sol taraf (9, 8...)
                ahp_val = number
            else: # Sağ taraf (1/2, 1/9...)
                ahp_val = 1.0 / number

        i, j = kriterler.index(k1), kriterler.index(k2)
        matrix[i, j] = ahp_val
        matrix[j, i] = 1.0 / ahp_val

    # Ağırlık Hesaplama
    col_sum = matrix.sum(axis=0)
    norm_matrix = matrix / col_sum
    weights = norm_matrix.mean(axis=1)
    
    # CR Hesaplama
    consistency_vector = np.dot(matrix, weights) / weights
    lambda_max = consistency_vector.mean()
    ci = (lambda_max - n) / (n - 1)
    ri = {1:0, 2:0, 3:0.58, 4:0.90, 5:1.12, 6:1.24}.get(n, 1.41)
    cr = ci / ri
    
    # Sonuç Gösterimi
    c_res1, c_res2 = st.columns([2, 1])
    
    df_results = pd.DataFrame({"Kriter": kriterler, "Ağırlık (%)": weights * 100})
    df_results = df_results.sort_values(by="Ağırlık (%)", ascending=False)
    
    with c_res1:
        st.dataframe(df_results.style.format("{:.2f}"))
        st.bar_chart(df_results.set_index("Kriter"))
        
    with c_res2:
        st.metric("Tutarlılık Oranı (CR)", f"{cr:.4f}")
        if cr <= 0.10:
            st.success("✅ Veriler Tutarlı")
        else:
            st.error("⚠️ Tutarsızlık Var (CR > 0.10)")