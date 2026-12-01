"""Interface locale Streamlit pour Frigo Malin."""
from __future__ import annotations

import os

# Nettoie aussi l’environnement du processus Streamlit avant le chargement de
# l’agent (le réglage Windows peut empêcher urllib de parler à Ollama).
os.environ.pop("SSLKEYLOGFILE", None)

import streamlit as st

from level2_agent import add_to_cart, execute_tool, load_cart, load_recipes, run_agent

st.set_page_config(page_title="Frigo Malin", page_icon="🥕", layout="wide")

st.markdown("""
<style>
    .stApp { background: #f6f8f3; }
    [data-testid="stHeader"] { background: rgba(0,0,0,0); }
    .hero { padding: 1.5rem 1.7rem; border-radius: 20px; color: #173b2c;
        background: linear-gradient(120deg, #e4f1e3, #fbf4dc); margin-bottom: 1.2rem; }
    .hero h1 { margin: 0; font-size: 2.4rem; }
    .hero p { margin: .4rem 0 0 0; font-size: 1.05rem; }
    div[data-testid="stVerticalBlockBorderWrapper"] { background: white; border-radius: 16px; }
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="hero">
  <h1>🥕 Frigo Malin</h1>
  <p>Trois idées de recettes à partir de ce que tu as déjà. Tu choisis, on calcule le reste.</p>
</div>
""", unsafe_allow_html=True)

recipes = load_recipes()
ingredient_names = sorted({item["name"] for recipe in recipes for item in recipe["ingredients"]})
if "frigo_result" not in st.session_state:
    st.session_state.frigo_result = None
if "selected_recipe_id" not in st.session_state:
    st.session_state.selected_recipe_id = None

with st.form("recipe_search"):
    st.subheader("Qu’as-tu dans ta cuisine ?")
    pantry = st.multiselect(
        "Ingrédients disponibles",
        options=ingredient_names,
        placeholder="Sélectionne un ou plusieurs ingrédients",
        help="Tu peux aussi ajouter des ingrédients libres dans le champ juste en dessous.",
    )
    other_ingredients = st.text_input(
        "Autres ingrédients",
        placeholder="Ex. citron, tofu, reste de riz",
        help="Sépare les ingrédients par des virgules.",
    )
    col_servings, col_request = st.columns([1, 3])
    with col_servings:
        servings = st.number_input("Portions", min_value=1, max_value=12, value=2, step=1)
    with col_request:
        request = st.text_input(
            "Envie ou contrainte",
            placeholder="Ex. végétarien, rapide, ajoute les achats au panier",
        )
    submitted = st.form_submit_button("Trouver des recettes", type="primary", use_container_width=True)

if submitted:
    extra = [item.strip() for item in other_ingredients.split(",") if item.strip()]
    full_pantry = list(dict.fromkeys([*pantry, *extra]))
    if not full_pantry:
        st.warning("Ajoute au moins un ingrédient pour commencer.")
    else:
        st.session_state.selected_recipe_id = None
        with st.spinner("Je cherche des recettes et vérifie les ingrédients…"):
            try:
                st.session_state.frigo_result = run_agent(
                    full_pantry, int(servings), request, confirm_actions=False
                )
            except Exception as exc:
                st.session_state.frigo_result = None
                st.error(f"La recherche n’a pas abouti : {exc}")

result = st.session_state.frigo_result
if result and result.get("recommendations"):
    st.subheader("Tes trois idées")
    st.caption("Les ingrédients à acheter sont calculés séparément pour chaque recette.")
    recipes_cols = st.columns(len(result["recommendations"]))
    for index, recipe in enumerate(result["recommendations"], start=1):
        with recipes_cols[index - 1]:
            with st.container(border=True):
                st.markdown(f"### {index}. {recipe['recipe_name']}")
                st.caption(f"Pour {recipe['servings']} portion(s)")
                st.write(recipe.get("description", "Une recette du catalogue."))
                st.markdown("**Tu as déjà**")
                st.write(", ".join(recipe["available_used"]) or "Aucun ingrédient reconnu")
                st.markdown("**À acheter**")
                if recipe["missing"]:
                    for item in recipe["missing"]:
                        st.write(f"• {item['name']} — {item['quantity']}")
                else:
                    st.success("Rien ne manque")
                with st.expander("Voir les étapes"):
                    for step_no, step in enumerate(recipe["steps"], start=1):
                        st.write(f"{step_no}. {step}")
                st.caption(f"Source : catalogue local · {recipe['recipe_id']}")
                if st.button("Choisir cette recette", key=f"choose_{recipe['recipe_id']}", use_container_width=True):
                    st.session_state.selected_recipe_id = recipe["recipe_id"]

    selected = next(
        (recipe for recipe in result["recommendations"]
         if recipe["recipe_id"] == st.session_state.selected_recipe_id),
        None,
    )
    if selected:
        st.success(f"Recette choisie : {selected['recipe_name']}")
        if selected["missing"]:
            if st.button("Ajouter les ingrédients manquants au panier", type="primary"):
                cart_result = add_to_cart(selected["missing"])
                st.success(f"Panier mis à jour ({cart_result['added']} article(s)).")
                st.rerun()
        else:
            st.info("Tous les ingrédients de cette recette sont déjà disponibles.")
elif result is not None:
    st.info("Aucune recette du catalogue ne correspond à cette demande.")

with st.sidebar:
    st.header("🧺 Liste de courses")
    cart = load_cart()
    if not cart:
        st.caption("Ton panier est vide.")
    else:
        for item in cart:
            left, right = st.columns([4, 1])
            left.write(f"**{item['name']}**\n\n{item['quantity']}")
            if right.button("×", key=f"remove_{item['name']}", help=f"Retirer {item['name']}"):
                execute_tool("cart_remove", {"names": [item["name"]]}, confirm_actions=False)
                st.rerun()
    st.divider()
    st.caption("Les prix Drive ne sont pas encore connectés.")

