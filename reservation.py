import streamlit as st
import json
import os
import pandas as pd
from streamlit_calendar import calendar # type: ignore
from datetime import date, datetime, timedelta

# --- CONFIGURATION ---
st.set_page_config(page_title="Villa Manager Pro", layout="wide", page_icon="🏡")

# --- GESTION DU FICHIER JSON ---
DB_FILE = "database_reservations.json"

def load_data():
    if os.path.exists(DB_FILE):
        try:
            with open(DB_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            return []
    return []

def save_data(data):
    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)

if 'reservations' not in st.session_state:
    st.session_state.reservations = load_data()

# --- FONCTION ANTI-CONFLIT ---
def est_disponible(nouveau_debut, nouvelle_fin, exclude_id=None):
    for res in st.session_state.reservations:
        if exclude_id and res.get('id') == exclude_id:
            continue
        existant_debut = date.fromisoformat(res['start'])
        existant_fin = date.fromisoformat(res['end'])
        if nouveau_debut < existant_fin and nouvelle_fin > existant_debut:
            return False, res['nom_client']
    return True, None

# --- MENU LATÉRAL ---
with st.sidebar:
    st.title("🏡 Villa Manager")
    menu = st.radio("Navigation", ["📅 Calendrier", "📋 Liste & Gestion", "➕ Ajouter un client"])
    st.divider()
    if st.button("🗑️ Effacer toute la base"):
        save_data([])
        st.session_state.reservations = []
        st.rerun()

# --- SECTION 1 : CALENDRIER (CORRIGÉ) ---
if menu == "📅 Calendrier":
    st.header("Planning de la Villa")
    
    col_m, col_a = st.columns(2)
    liste_mois = {"Janvier": "01", "Février": "02", "Mars": "03", "Avril": "04", "Mai": "05", "Juin": "06", "Juillet": "07", "Août": "08", "Septembre": "09", "Octobre": "10", "Novembre": "11", "Décembre": "12"}
    
    # On utilise st.session_state pour garder la date stable
    default_m = list(liste_mois.keys())[datetime.now().month - 1]
    mois_nom = col_m.selectbox("Mois", list(liste_mois.keys()), index=list(liste_mois.keys()).index(default_m))
    annee_val = col_a.selectbox("Année", [2024, 2025, 2026, 2027, 2028], index=2)
    
    date_cible = f"{annee_val}-{liste_mois[mois_nom]}-01"
    
    calendar_options = {
        "headerToolbar": {"left": "today prev,next", "center": "title", "right": "dayGridMonth,listMonth"},
        "initialView": "dayGridMonth",
        "initialDate": date_cible,
        "locale": "fr",
        "height": 600
    }
    
    # IMPORTANT: On fixe la clé pour éviter le bug de rendu
    calendar(events=st.session_state.reservations, options=calendar_options, key="villa_calendar")

# --- SECTION 2 : LISTE & GESTION ---
elif menu == "📋 Liste & Gestion":
    st.header("📋 Gestion des Réservations")
    
    if not st.session_state.reservations:
        st.info("Aucune réservation.")
    else:
        df = pd.DataFrame(st.session_state.reservations)
        df['Date_dt'] = pd.to_datetime(df['start'])
        mois_fr = {1: "Janvier", 2: "Février", 3: "Mars", 4: "Avril", 5: "Mai", 6: "Juin", 7: "Juillet", 8: "Août", 9: "Septembre", 10: "Octobre", 11: "Novembre", 12: "Décembre"}
        
        col_f1, col_f2 = st.columns(2)
        annee_c = col_f1.selectbox("Année", options=["Toutes"] + [str(a) for a in sorted(df['Date_dt'].dt.year.unique())])
        mois_c = col_f2.selectbox("Mois", options=["Tous"] + list(mois_fr.values()))

        filtered_df = df.copy()
        if annee_c != "Toutes": filtered_df = filtered_df[filtered_df['Date_dt'].dt.year == int(annee_c)]
        if mois_c != "Tous":
            num_m = [k for k, v in mois_fr.items() if v == mois_c][0]
            filtered_df = filtered_df[filtered_df['Date_dt'].dt.month == num_m]

        st.metric("Total à recevoir", f"{int(filtered_df['reste'].sum()):,} Ar".replace(',', ' '))
        
        for _, r in filtered_df.sort_values(by="start", ascending=False).iterrows():
            # Utilisation de colonnes Streamlit standard plutôt que du HTML complexe pour éviter les erreurs de Node
            with st.container(border=True):
                st.subheader(f"👤 {r['nom_client']}")
                st.write(f"📅 **{r['start']}** au **{r['end']}** ({r['nuits']} nuits)")
                st.write(f"👥 {r['personnes']} pers. | ⛽ Gaz: {r['gaz']}")
                st.write(f"💰 Reste : :red[{int(r['reste']):,} Ar]".replace(',', ' '))
                
                c1, c2 = st.columns(2)
                with c1.expander("🛠️ Modifier"):
                    new_reste = st.number_input("Reste à payer", value=int(r['reste']), key=f"re_{r['id']}")
                    if st.button("Sauvegarder", key=f"s_{r['id']}"):
                        for item in st.session_state.reservations:
                            if item['id'] == r['id']: item['reste'] = new_reste
                        save_data(st.session_state.reservations)
                        st.rerun()
                
                if c2.button("🗑️ Supprimer", key=f"d_{r['id']}", type="primary", use_container_width=True):
                    st.session_state.reservations = [item for item in st.session_state.reservations if item['id'] != r['id']]
                    save_data(st.session_state.reservations)
                    st.rerun()

# --- SECTION 3 : AJOUTER ---
elif menu == "➕ Ajouter un client":
    st.header("➕ Nouveau Client")
    with st.container(border=True):
        nom = st.text_input("Nom du client")
        c1, c2 = st.columns(2)
        d_debut = c1.date_input("Arrivée", value=date.today())
        d_fin = c2.date_input("Départ", value=date.today() + timedelta(days=1))
        
        nb_n = (d_fin - d_debut).days
        if nb_n > 0: st.info(f"Séjour de {nb_n} nuits")
        
        col_a, col_b = st.columns(2)
        pers = col_a.number_input("Personnes", min_value=1, step=1)
        gaz = col_b.radio("Gaz ?", ["Non", "Oui"], horizontal=True)
        
        col_c, col_d = st.columns(2)
        acompte = col_c.number_input("Acompte (Ar)", min_value=0, step=5000)
        reste = col_d.number_input("Reste (Ar)", min_value=0, step=5000)

        if st.button("🚀 Enregistrer la réservation", use_container_width=True):
            if nom and nb_n > 0:
                dispo, confl = est_disponible(d_debut, d_fin)
                if not dispo: st.error(f"🚫 Déjà pris par {confl}")
                else:
                    res = {
                        "id": int(datetime.now().timestamp()),
                        "title": f"{nom} | {nb_n}n | Gaz: {gaz}",
                        "nom_client": nom, "start": d_debut.isoformat(), "end": d_fin.isoformat(),
                        "nuits": nb_n, "acompte": acompte, "reste": reste, "personnes": pers, "gaz": gaz,
                        "allDay": True, "color": "#28a745" if gaz == "Oui" else "#007bff"
                    }
                    st.session_state.reservations.append(res)
                    save_data(st.session_state.reservations)
                    st.balloons()
                    st.success("Enregistré !")
