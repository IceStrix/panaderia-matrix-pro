import streamlit as st # Librería principal para la interfaz web
import pandas as pd    # Para el manejo de datos en tablas (DataFrames)
import numpy as np     # Para operaciones matemáticas vectoriales
import altair as alt  # Librería de gráficos avanzada para control de márgenes
import re              # Expresiones regulares para validación de texto
from bakery_logic import CalculadorCostos # Importa la lógica matemática personalizada

# Configuración de la pestaña del navegador y disposición de la página
st.set_page_config(page_title="Panadería Matrix Pro", layout="wide", page_icon="")

# --- DISEÑO VISUAL (CSS) ---
# Personalización de fuentes, colores de fondo y bordes de las tarjetas de métricas
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@300;400;500&display=swap');
*, html, body { font-family: 'DM Sans', sans-serif; }
.stApp { background-color: #f9f5f2; }
.stButton > button { background: linear-gradient(135deg, #c4a882 0%, #b8957a 100%) !important; color: #fff !important; border-radius: 50px !important; border: none; }
div[data-testid="metric-container"] { background: #fff !important; border: 1px solid #ede5de !important; border-radius: 16px !important; padding: 1.4rem 1.2rem !important; }
</style>
""", unsafe_allow_html=True)

# Instanciamos la clase que contiene las fórmulas de álgebra lineal
modelo = CalculadorCostos()

# --- PANEL LATERAL (SIDEBAR): CONFIGURACIÓN Y VALIDACIONES ---
with st.sidebar:
    st.header("Configuración")
    # Entradas numéricas para definir dimensiones de la matriz
    num_prod = st.number_input("¿Cuántos productos?", 1, 10, value=3)
    num_ins = st.number_input("¿Cuántos insumos?", 1, 10, value=2)
    st.divider()
    
    # VALIDACIÓN DE TEXTO: Solo permite letras en nombres de productos
    nombres_productos = []
    for i in range(num_prod):
        val_p = st.text_input(f"Producto {i+1}", value=["Pan", "Pastel", "Galleta"][i] if i<3 else f"P{i+1}", key=f"p{i}")
        nombre_limpio = re.sub(r'[^a-zA-Z\s]', '', val_p) # Elimina números y símbolos
        if val_p != nombre_limpio:
            st.warning(f"Nombre de '{val_p}' ajustado: solo letras.")
        nombres_productos.append(nombre_limpio if nombre_limpio else f"P{i+1}")
        
    # VALIDACIÓN DE TEXTO: Solo permite letras en nombres de insumos
    nombres_insumos = []
    for j in range(num_ins):
        val_i = st.text_input(f"Insumo {j+1}", value=["Harina", "Azucar", "Huevos"][j] if j<3 else f"I{j+1}", key=f"i{j}")
        nombre_limpio = re.sub(r'[^a-zA-Z\s]', '', val_i)
        if val_i != nombre_limpio:
            st.warning(f"Insumo '{val_i}' ajustado: solo letras.")
        nombres_insumos.append(nombre_limpio if nombre_limpio else f"I{j+1}")

    # Slider para simular la utilidad según volumen de venta
    cant_vender = st.slider("Unidades a simular", 1, 500, 100)

# --- SECCIÓN 1: MATRIZ DE RECETAS (A) ---
st.header("1. Matriz de Recetas (A)")
# Creamos un DataFrame inicial de ceros basado en las dimensiones elegidas
df_base = pd.DataFrame(np.zeros((num_prod, num_ins)), index=nombres_productos, columns=nombres_insumos)
# Valores precargados por defecto para el ejemplo
if num_prod >= 3 and num_ins >= 2:
    df_base.iloc[0:3, 0:2] = [[2.0, 1.0], [3.0, 2.0], [1.0, 1.5]]

# Editor de datos interactivo para que el usuario llene la matriz
matriz_editada = st.data_editor(df_base, use_container_width=True)

# VALIDACIÓN ANTI-NEGATIVOS: Avisa si hay errores y limpia los datos con .clip()
if (matriz_editada < 0).any().any():
    st.error("⚠️ Se detectaron valores negativos en la matriz. Se usarán como 0 para los cálculos.")
matriz_final = matriz_editada.clip(lower=0)

# --- SECCIÓN 2: PARÁMETROS FINANCIEROS (VECTORES) ---
st.header("2. Parámetros Financieros")
c1, c2 = st.columns(2)
with c1:
    # Costos de insumos (min_value=0 asegura que no haya precios negativos)
    vec_ins = [st.number_input(f"Costo {ins}", min_value=0.0, value=500.0, key=f"ci{ins}") for ins in nombres_insumos]
with c2:
    # Precios de venta al público
    vec_ven = [st.number_input(f"Venta {prod}", min_value=0.0, value=3500.0, key=f"vv{prod}") for prod in nombres_productos]

# --- PROCESAMIENTO PRINCIPAL ---
if st.button("📊 EJECUTAR ANÁLISIS INTEGRAL", use_container_width=True):
    # Convertimos los datos de la interfaz en arreglos de NumPy para álgebra lineal
    m_val = matriz_final.values
    # Ejecutamos todos los cálculos matemáticos desde bakery_logic
    costos, utils, u_tot, c_inf, prod_opt, A_T, c_trans, A_calc = modelo.calcular_todo(m_val, vec_ins, vec_ven, cant_vender)
    
    # --- SECCIÓN 3: DASHBOARD DE RENTABILIDAD ---
    st.header(f"3. Rentabilidad ({cant_vender} unidades)")
    cols = st.columns(num_prod)
    for i in range(num_prod):
        # El color del indicador cambia si hay ganancia (verde) o pérdida (rojo)
        sentido_color = "normal" if u_tot[i] > 0 else "inverse"
        label_status = "Ganancia" if u_tot[i] > 0 else "Pérdida"
        cols[i].metric(label=nombres_productos[i], value=f"${u_tot[i]:,.2f} {label_status}", 
                       delta=f"Costo: ${costos[i]:,.0f}", delta_color=sentido_color)

    # GRÁFICO 1: PUNTO DE EQUILIBRIO (Márgenes corregidos para números grandes)
    st.subheader("Gráfico: Punto de Equilibrio (Costo vs Venta)")
    df1 = pd.DataFrame({"Producto": nombres_productos, "Costo Unitario": costos, "Precio Venta": vec_ven}).melt("Producto")
    chart1 = alt.Chart(df1).mark_bar().encode(
        x=alt.X("Producto:N", axis=alt.Axis(labelAngle=0)), # Nombres horizontales para lectura fácil
        y=alt.Y("value:Q", title="Pesos ($)"),
        color="variable:N"
    ).properties(height=400).configure_axisY(minExtent=80) # minExtent evita que el eje Y se corte
    st.altair_chart(chart1, use_container_width=True)

    # --- SECCIÓN 4: ESCENARIO DE INFLACIÓN ---
    st.header("4. Escenario de Inflación (+15%)")
    df2 = pd.DataFrame({"Producto": nombres_productos, "Hoy": costos, "Inflación": c_inf}).melt("Producto")
    chart2 = alt.Chart(df2).mark_line(point=True).encode(
        x=alt.X("Producto:N", axis=alt.Axis(labelAngle=0)),
        y=alt.Y("value:Q", title="Costo ($)"),
        color="variable:N"
    ).properties(height=400).configure_axisY(minExtent=80)
    st.altair_chart(chart2, use_container_width=True)

    # --- SECCIÓN 5: PLANIFICACIÓN (MODELADO INVERSO) ---
    st.header("5. Planificación de Producción")
    # Mostramos la fórmula matemática en LaTeX según el tipo de matriz
    if m_val.shape[0] == m_val.shape[1]:
        st.latex(r"X = A^{-1} \cdot \vec{b}") # Inversa para matrices cuadradas
    else:
        st.latex(r"X = A^{+} \cdot \vec{b}") # Pseudoinversa para no cuadradas

    # --- SECCIÓN 6: EXPLICACIÓN PASO A PASO (EXPANDER) ---
    with st.expander("📚 Ver Fórmulas, Sustitución y Procedimiento"):
        # A. PRODUCTO PUNTO: Explicación detallada del primer cálculo
        st.subheader("A. Cálculo de Costos (Producto Punto)")
        st.write(f"Operación para: *{nombres_productos[0]}*")
        st.write("*1. Fórmula Original:*")
        st.latex(r"Costos = A \cdot \vec{b}")
        fila_act = m_val[0]
        # Generamos dinámicamente el texto de la suma de multiplicaciones
        explicacion_a = " + ".join([f"({fila_act[j]} \cdot {vec_ins[j]})" for j in range(len(vec_ins))])
        st.write("*2. Sustitución con tus datos:*")
        st.latex(rf"Costos = {explicacion_a}")
        st.write("*3. Resultado Final:*")
        st.latex(rf"Costos = {costos[0]}")

        st.divider()

        # B. OPERACIÓN ESCALAR: Demostración de la inflación
        st.subheader("B. Inflación (Operación Escalar)")
        st.write("*1. Fórmula Original:*")
        st.latex(r"Costos_{Inf} = 1.15 \cdot Costos_{Hoy}")
        st.write("*2. Sustitución con tus datos:*")
        st.latex(rf"1.15 \cdot {costos[0]}")
        st.write("*3. Resultado Final:*")
        st.latex(rf"Costos_{{Inf}} = {c_inf[0]}")

        st.divider()

        # C. PLANIFICACIÓN: Muestra la matriz inversa y los resultados finales
        st.subheader("C. Planificación (Matriz Inversa/Pseudoinversa)")
        st.write("*1. Fórmula Original:*")
        st.latex(r"X = A^{-1} \cdot \vec{Presupuesto}")
        if A_calc is not None:
            st.write("*2. Matriz calculada:*")
            st.dataframe(pd.DataFrame(A_calc))
            st.write("*3. Explicación del Total de Unidades sugeridas:*")
            for i in range(len(prod_opt)):
                if i < len(nombres_productos):
                    txt_uni = f"*{nombres_productos[i]}:* {abs(prod_opt[i]):,.2f} unidades totales."
                    if u_tot[i] > 0: st.success(txt_uni)
                    else: st.error(txt_uni + " (Pérdida)")

    # --- SECCIÓN 7: MATRIZ TRANSPUESTA (A^T) ---
    st.header("6. Matriz Transpuesta")
    st.dataframe(pd.DataFrame(A_T, index=nombres_insumos, columns=nombres_productos))
    
    # --- SECCIÓN 8: EXPORTACIÓN DE RESULTADOS ---
    st.divider()
    df_excel = pd.DataFrame({"Producto": nombres_productos, "Costo": costos, "Venta": vec_ven, "Utilidad": u_tot})
    # Preparamos el archivo CSV para descarga con codificación compatible para Excel
    csv = df_excel.to_csv(index=False, sep=';').encode('utf-8-sig')
    st.download_button("📥 Descargar Reporte Integral (Excel)", csv, "reporte.csv", "text/csv", use_container_width=True)