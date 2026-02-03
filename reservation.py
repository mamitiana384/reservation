import streamlit as st
import json
import os
import pandas as pd
from streamlit_calendar import calendar # type: ignore
from datetime import date, datetime

# --- CONFIGURATION ET STOCKAGE ---
st.set_page_config(page_title="Villa Manager Pro", layout="wide", page_icon="🏡")
DB_FILE = "database_reservations.json"

def load_data():
    if os.path.exists(DB_FILE):
        with open(DB_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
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

# --- SECTION 1 : CALENDRIER ---
if menu == "📅 Calendrier":
    st.header("Planning de la Villa")
    col_m, col_a = st.columns(2)
    liste_mois = {"Janvier": "01", "Février": "02", "Mars": "03", "Avril": "04", "Mai": "05", "Juin": "06", "Juillet": "07", "Août": "08", "Septembre": "09", "Octobre": "10", "Novembre": "11", "Décembre": "12"}
    mois_nom = col_m.selectbox("Mois", list(liste_mois.keys()), index=datetime.now().month - 1)
    annee_val = col_a.selectbox("Année", [2024, 2025, 2026, 2027, 2028], index=2)
    
    date_cible = f"{annee_val}-{liste_mois[mois_nom]}-01"
    calendar_options = {"headerToolbar": {"left": "today prev,next", "center": "title", "right": "dayGridMonth,listMonth"}, "initialView": "dayGridMonth", "initialDate": date_cible, "locale": "fr"}
    calendar(events=st.session_state.reservations, options=calendar_options, key=f"cal_{date_cible}")

# --- SECTION 2 : LISTE, FILTRES ET GESTION ---
# --- SECTION 2 : LISTE, FILTRES ET GESTION (DESIGN MOBILE/MODERNE) ---
elif menu == "📋 Liste & Gestion":
    st.header("📋 Historique et Gestion")
    
    # CSS pour embellir les cartes
    st.markdown("""
        <style>
        .res-card {
            background-color: #ffffff;
            padding: 20px;
            border-radius: 15px;
            border-left: 8px solid #007bff;
            box-shadow: 2px 2px 10px rgba(0,0,0,0.1);
            margin-bottom: 20px;
            color: #1f1f1f;
        }
        .res-header { font-size: 20px; font-weight: bold; color: #007bff; }
        .res-details { font-size: 16px; margin-top: 5px; }
        .res-money { font-weight: bold; color: #d9534f; }
        </style>
    """, unsafe_allow_html=True)

    if not st.session_state.reservations:
        st.info("Aucune réservation enregistrée.")
    else:
        # --- FILTRES ---
        df = pd.DataFrame(st.session_state.reservations)
        df['Date_dt'] = pd.to_datetime(df['start'])
        df['Année_int'] = df['Date_dt'].dt.year
        df['Mois_int'] = df['Date_dt'].dt.month
        
        mois_fr = {1: "Janvier", 2: "Février", 3: "Mars", 4: "Avril", 5: "Mai", 6: "Juin", 7: "Juillet", 8: "Août", 9: "Septembre", 10: "Octobre", 11: "Novembre", 12: "Décembre"}

        with st.expander("🔎 Filtrer les résultats", expanded=True):
            col_f1, col_f2 = st.columns(2)
            annee_choisie = col_f1.selectbox("Année", options=["Toutes"] + [str(a) for a in sorted(df['Année_int'].unique())])
            choix_mois = col_f2.selectbox("Mois", options=["Tous"] + list(mois_fr.values()))

        # Application des filtres
        filtered_df = df.copy()
        if annee_choisie != "Toutes":
            filtered_df = filtered_df[filtered_df['Année_int'] == int(annee_choisie)]
        if choix_mois != "Tous":
            num_mois = [k for k, v in mois_fr.items() if v == choix_mois][0]
            filtered_df = filtered_df[filtered_df['Mois_int'] == num_mois]

        # Résumé financier
        total_reste = filtered_df['reste'].sum()
        st.metric("Total restant à percevoir", f"{total_reste:,} Ariary".replace(',', ' '))

        st.divider()

        # --- AFFICHAGE SOUS FORME DE CARTES ---
        if not filtered_df.empty:
            for index, r in filtered_df.sort_values(by="start", ascending=False).iterrows():
                # Couleur de la bordure selon le Gaz
                border_color = "#28a745" if r['gaz'] == "Oui" else "#007bff"
                
                st.markdown(f"""
                    <div style="background-color: #ffffff; padding: 15px; border-radius: 12px; border-left: 8px solid {border_color}; box-shadow: 2px 2px 8px rgba(0,0,0,0.05); margin-bottom: 15px;">
                        <div style="font-size: 18px; font-weight: bold; color: {border_color};">👤 {r['nom_client']}</div>
                        <div style="font-size: 14px; color: #555;">📅 Du <b>{r['start']}</b> au <b>{r['end']}</b> ({r['nuits']} nuits)</div>
                        <div style="font-size: 14px; margin-top: 5px;">👥 {r['personnes']} pers. | ⛽ Gaz: {r['gaz']} | 📱 FB: {r['nom_fb']}</div>
                        <div style="font-size: 15px; margin-top: 5px; font-weight: bold;">💰 Reste : <span style="color: #d9534f;">{r['reste']:,} Ariary</span></div>
                    </div>
                """.replace(',', ' '), unsafe_allow_html=True)
                
                # Boutons d'actions alignés
                c_edit, c_del, c_empty = st.columns([1, 1, 2])
                
                # Zone de modification (Expander spécifique pour chaque carte)
                with c_edit.expander("🛠️ Modifier"):
                    new_nom = st.text_input("Nom", value=r['nom_client'], key=f"nom_{r['id']}")
                    new_pers = st.number_input("Personnes", value=r['personnes'], key=f"p_{r['id']}")
                    new_gaz = st.radio("Gaz ?", ["Non", "Oui"], index=0 if r['gaz'] == "Non" else 1, horizontal=True, key=f"g_{r['id']}")
                    new_acompte = st.number_input("Acompte", value=r['acompte'], key=f"ac_{r['id']}")
                    new_reste = st.number_input("Reste", value=r['reste'], key=f"re_{r['id']}")
                    
                    if st.button("Enregistrer", key=f"btn_save_{r['id']}", use_container_width=True):
                        for item in st.session_state.reservations:
                            if item['id'] == r['id']:
                                item.update({
                                    "title": f"{new_nom} | {r['nuits']}n | {new_pers}p | Gaz: {new_gaz}",
                                    "nom_client": new_nom, "personnes": new_pers, "gaz": new_gaz,
                                    "acompte": new_acompte, "reste": new_reste,
                                    "color": "#28a745" if new_gaz == "Oui" else "#007bff"
                                })
                        save_data(st.session_state.reservations)
                        st.success("Mis à jour !")
                        st.rerun()

                if c_del.button("🗑️ Supprimer", key=f"btn_del_{r['id']}", type="primary", use_container_width=True):
                    st.session_state.reservations = [item for item in st.session_state.reservations if item['id'] != r['id']]
                    save_data(st.session_state.reservations)
                    st.warning("Supprimé.")
                    st.rerun()
                
                st.write("---")
        else:
            st.warning("Aucune réservation trouvée.")

# --- SECTION 3 : AJOUTER UN CLIENT ---
elif menu == "➕ Ajouter un client":
    st.header("Nouvelle Réservation")
    with st.container(border=True):
        col1, col2 = st.columns(2)
        with col1:
            nom = st.text_input("Nom du client")
            fb = st.text_input("Lien / Nom Facebook")
            pers = st.number_input("Nombre de personnes", min_value=1, step=1)
            gaz = st.radio("Utilisation du Gaz ?", ["Non", "Oui"], horizontal=True)
        with col2:
            d_debut = st.date_input("Date d'arrivée", value=date.today())
            d_fin = st.date_input("Date de départ", value=date.today())
            nb_jours = (d_fin - d_debut).days
            if nb_jours <= 0:
                st.error("Erreur de date.")
            else:
                st.metric("Durée du séjour", f"{nb_jours} nuits")
        st.divider()
        c3, c4 = st.columns(2)
        acompte = c3.number_input("Acompte payé (Ariary)", min_value=0)
        reste = c4.number_input("Reste à payer (Ariary)", min_value=0)

        if st.button("Confirmer et Enregistrer", use_container_width=True):
            if nom and nb_jours > 0:
                dispo, nom_conflit = est_disponible(d_debut, d_fin)
                if not dispo:
                    st.error(f"🚫 Conflit : Déjà pris par {nom_conflit}.")
                else:
                    nouvelle_res = {
                        "id": int(datetime.now().timestamp()),
                        "title": f"{nom} | {nb_jours}n | {pers}p | Gaz: {gaz}",
                        "nom_client": nom, "nom_fb": fb, "start": d_debut.isoformat(), "end": d_fin.isoformat(),
                        "nuits": nb_jours, "acompte": acompte, "reste": reste, "personnes": pers, "gaz": gaz,
                        "allDay": True, "color": "#28a745" if gaz == "Oui" else "#007bff"
                    }
                    st.session_state.reservations.append(nouvelle_res)
                    save_data(st.session_state.reservations)
                    st.balloons() 
                    st.success("Enregistré !")