import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime
import re

# Configuración de la página
st.set_page_config(page_title="Reporte de Tickets", layout="wide")

# Título principal
st.title("Reporte de Tickets - Análisis Detallado")

# Sidebar para filtros
st.sidebar.header("Filtros")

# Función para convertir el formato "X días YY:HH" a número decimal
def convertir_tiempo_a_dias(tiempo_str):
    """Convierte formato '22 días 20:00' a días decimal (22.83)"""
    if pd.isna(tiempo_str) or tiempo_str == '':
        return 0.0
    
    try:
        # Si ya es número, retornar como float
        if isinstance(tiempo_str, (int, float)):
            return float(tiempo_str)
        
        # Convertir a string y limpiar
        tiempo_str = str(tiempo_str).lower().strip()
        
        # Patrón para "X días HH:MM" o "X días HH:MM"
        patron = r'(\d+)\s*días?\s*(\d+):(\d+)'
        match = re.search(patron, tiempo_str)
        
        if match:
            dias = int(match.group(1))
            horas = int(match.group(2))
            minutos = int(match.group(3))
            
            # Convertir a días decimal
            total_dias = dias + (horas / 24) + (minutos / 1440)
            return round(total_dias, 2)
        
        # Patrón para solo "X días"
        patron_solo_dias = r'(\d+)\s*días?'
        match = re.search(patron_solo_dias, tiempo_str)
        if match:
            return float(match.group(1))
        
        # Si no coincide con ningún patrón, intentar convertir a float directamente
        return float(tiempo_str)
    
    except:
        return 0.0

# Función para procesar diferentes formatos de archivo
def procesar_archivo(uploaded_file):
    try:
        # Leer el archivo
        file_extension = uploaded_file.name.split('.')[-1].lower()
        
        if file_extension in ['xls', 'xlsx']:
            df = pd.read_excel(uploaded_file)
        elif file_extension == 'csv':
            df = pd.read_csv(uploaded_file)
        else:
            st.error(f"Formato no soportado: {file_extension}")
            return None
        
        # Limpiar nombres de columnas
        df.columns = df.columns.str.strip()
        
        # Mapeo flexible de columnas
        mapeo_columnas = {
            'usuario asignado': 'Usuario asignado',
            'usuario': 'Usuario asignado',
            'asignado': 'Usuario asignado',
            'asignado a': 'Usuario asignado',
            'estatus': 'Estatus',
            'status': 'Estatus',
            'activo': 'Activo',
            'fecha de creación': 'Fecha de creación',
            'fecha creación': 'Fecha de creación',
            'fecha de creacion': 'Fecha de creación',
            'fecha creacion': 'Fecha de creación',
            'fecha de cierre': 'Fecha de Cierre',
            'fecha cierre': 'Fecha de Cierre',
            'calificación': 'Calificación',
            'calificacion': 'Calificación',
            'dias/horas transcurridas': 'Dias/Horas Transcurridas',
            'dias transcurridos': 'Dias/Horas Transcurridas',
            'tiempo transcurrido': 'Dias/Horas Transcurridas',
            'observaciones': 'Observaciones',
            'observación': 'Observaciones'
        }
        
        # Renombrar columnas
        nuevos_nombres = {}
        for col in df.columns:
            col_lower = col.lower().strip()
            if col_lower in mapeo_columnas:
                nuevos_nombres[col] = mapeo_columnas[col_lower]
        
        if nuevos_nombres:
            df = df.rename(columns=nuevos_nombres)
        
        # Procesar fechas
        for fecha_col in ['Fecha de creación', 'Fecha de Cierre']:
            if fecha_col in df.columns:
                df[fecha_col] = pd.to_datetime(df[fecha_col], errors='coerce')
        
        # Procesar la columna de tiempo
        if 'Dias/Horas Transcurridas' in df.columns:
            # Aplicar la conversión a cada valor
            df['Dias/Horas Transcurridas'] = df['Dias/Horas Transcurridas'].apply(convertir_tiempo_a_dias)
        else:
            # Calcular si tenemos ambas fechas
            if 'Fecha de creación' in df.columns and 'Fecha de Cierre' in df.columns:
                df['Dias/Horas Transcurridas'] = (df['Fecha de Cierre'] - df['Fecha de creación']).dt.total_seconds() / 86400
                df['Dias/Horas Transcurridas'] = df['Dias/Horas Transcurridas'].round(2)
            else:
                df['Dias/Horas Transcurridas'] = 0.0
        
        # Asegurar que sea numérico
        df['Dias/Horas Transcurridas'] = pd.to_numeric(df['Dias/Horas Transcurridas'], errors='coerce').fillna(0)
        
        # Procesar calificación
        if 'Calificación' in df.columns:
            df['Calificación'] = pd.to_numeric(df['Calificación'], errors='coerce').fillna(0)
        
        return df
        
    except Exception as e:
        st.error(f"Error al procesar el archivo: {str(e)}")
        return None

# Cargar archivo
st.markdown("""
### Sube tu archivo
Formatos soportados: **XLS**, **XLSX**, **CSV**
""")

uploaded_file = st.file_uploader(
    "Selecciona un archivo", 
    type=["xls", "xlsx", "csv"]
)

if uploaded_file is not None:
    # Procesar datos
    with st.spinner('Procesando archivo...'):
        df = procesar_archivo(uploaded_file)
    
    if df is not None and not df.empty:

        # Sidebar filters
        st.sidebar.subheader("Filtrar por:")
        
        # Filtro de usuario
        if 'Usuario asignado' in df.columns:
            usuarios = ['Todos'] + sorted(df['Usuario asignado'].dropna().unique().tolist())
            usuario_seleccionado = st.sidebar.selectbox("Usuario asignado", usuarios)
        else:
            usuario_seleccionado = 'Todos'
        
        # Filtro de fechas
        if 'Fecha de creación' in df.columns and not df['Fecha de creación'].isna().all():
            fecha_min = df['Fecha de creación'].min().date()
            fecha_max = df['Fecha de creación'].max().date()
            
            col1, col2 = st.sidebar.columns(2)
            with col1:
                fecha_inicio = st.date_input("Fecha inicio", fecha_min)
            with col2:
                fecha_fin = st.date_input("Fecha fin", fecha_max)
        else:
            fecha_inicio = datetime.now().date()
            fecha_fin = datetime.now().date()
        
        # Aplicar filtros
        df_filtrado = df.copy()
        
        if usuario_seleccionado != 'Todos' and 'Usuario asignado' in df.columns:
            df_filtrado = df_filtrado[df_filtrado['Usuario asignado'] == usuario_seleccionado]
        
        if 'Fecha de creación' in df.columns:
            df_filtrado = df_filtrado[
                (df_filtrado['Fecha de creación'].dt.date >= fecha_inicio) & 
                (df_filtrado['Fecha de creación'].dt.date <= fecha_fin)
            ]
        
        # Mostrar métricas si hay datos
        if not df_filtrado.empty:
            # ============================================
            # MÉTRICAS PRINCIPALES
            # ============================================
            st.header("Métricas Generales")
            
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                total_tickets = len(df_filtrado)
                st.metric("Total Tickets", total_tickets)
            
            with col2:
                if 'Usuario asignado' in df.columns:
                    usuarios_unicos = df_filtrado['Usuario asignado'].nunique()
                    st.metric("Usuarios Activos", usuarios_unicos)
                else:
                    st.metric("Usuarios Activos", "N/A")
            
            with col3:
                tiempo_promedio = df_filtrado['Dias/Horas Transcurridas'].mean()
                st.metric("Tiempo Promedio", f"{tiempo_promedio:.1f} días")
            
            with col4:
                if 'Estatus' in df.columns:
                    tickets_cerrados = len(df_filtrado[df_filtrado['Estatus'].str.upper() == 'CERRADO'])
                    st.metric("Tickets Cerrados", tickets_cerrados)
                else:
                    tickets_cerrados = len(df_filtrado)
                    st.metric("Tickets Cerrados", tickets_cerrados)
            
            st.divider()
            
            # ============================================
            # ANÁLISIS POR USUARIO
            # ============================================
            if 'Usuario asignado' in df.columns:
                st.header("Análisis por Usuario")
                
                col1, col2 = st.columns(2)
                
                with col1:
                    # Tickets por usuario
                    tickets_por_usuario = df_filtrado['Usuario asignado'].value_counts().reset_index()
                    tickets_por_usuario.columns = ['Usuario', 'Cantidad']
                    
                    if not tickets_por_usuario.empty:
                        fig_barras = px.bar(
                            tickets_por_usuario, 
                            x='Usuario', 
                            y='Cantidad',
                            title='Tickets por Usuario',
                            color='Cantidad',
                            color_continuous_scale='Viridis',
                            text='Cantidad'
                        )
                        fig_barras.update_traces(textposition='outside')
                        fig_barras.update_layout(showlegend=False)
                        st.plotly_chart(fig_barras, use_container_width=True)
                
                with col2:
                    # Distribución
                    if not tickets_por_usuario.empty:
                        fig_pastel = px.pie(
                            tickets_por_usuario, 
                            values='Cantidad', 
                            names='Usuario',
                            title='Distribución de Tickets',
                            hole=0.4
                        )
                        fig_pastel.update_traces(textposition='inside', textinfo='percent+label')
                        st.plotly_chart(fig_pastel, use_container_width=True)
                
                # Tiempo promedio por usuario
                st.subheader("Tiempo promedio de resolución por usuario")
                
                tiempo_promedio_usuario = df_filtrado.groupby('Usuario asignado')['Dias/Horas Transcurridas'].agg(['mean', 'count', 'max']).reset_index()
                tiempo_promedio_usuario.columns = ['Usuario', 'Tiempo Promedio (días)', 'Cantidad Tickets', 'Máximo (días)']
                tiempo_promedio_usuario = tiempo_promedio_usuario.sort_values('Tiempo Promedio (días)', ascending=False)
                
                # Formatear para mostrar
                tiempo_promedio_usuario['Tiempo Promedio (días)'] = tiempo_promedio_usuario['Tiempo Promedio (días)'].round(1)
                tiempo_promedio_usuario['Máximo (días)'] = tiempo_promedio_usuario['Máximo (días)'].round(1)
                
                st.dataframe(
                    tiempo_promedio_usuario,
                    use_container_width=True,
                    hide_index=True
                )
                
                st.divider()
            
            # ============================================
            # ANÁLISIS DE OBSERVACIONES
            # ============================================
            if 'Observaciones' in df.columns:
                st.header("Análisis de Observaciones")
                
                # Mostrar observaciones
                cols_mostrar = []
                if 'Usuario asignado' in df.columns:
                    cols_mostrar.append('Usuario asignado')
                if 'Fecha de creación' in df.columns:
                    cols_mostrar.append('Fecha de creación')
                cols_mostrar.append('Observaciones')
                if 'Dias/Horas Transcurridas' in df.columns:
                    cols_mostrar.append('Dias/Horas Transcurridas')
                
                observaciones_df = df_filtrado[cols_mostrar].copy()
                
                if 'Fecha de creación' in observaciones_df.columns:
                    observaciones_df['Fecha de creación'] = observaciones_df['Fecha de creación'].dt.strftime('%Y-%m-%d')
                
                if 'Dias/Horas Transcurridas' in observaciones_df.columns:
                    observaciones_df['Dias/Horas Transcurridas'] = observaciones_df['Dias/Horas Transcurridas'].round(1).astype(str) + ' días'
                
                st.dataframe(
                    observaciones_df,
                    use_container_width=True,
                    hide_index=True
                )
                
                # Análisis de palabras clave
                st.subheader("Análisis de palabras clave")
                
                # Unir todas las observaciones
                todas_obs = ' '.join(df_filtrado['Observaciones'].dropna().astype(str))
                
                # Palabras a buscar
                palabras_clave = {
                    'sistemas': 0,
                    'clave': 0,
                    'problema': 0,
                    'usuario': 0,
                    'solución': 0,
                    'atraso': 0,
                    'contpaq': 0,
                    'mantenimiento': 0,
                    'correo': 0,
                    'archivos': 0,
                    'respuesta': 0,
                    'tardia': 0
                }
                
                # Contar ocurrencias
                for palabra in palabras_clave.keys():
                    count = df_filtrado['Observaciones'].str.lower().str.contains(palabra, na=False).sum()
                    if count > 0:
                        palabras_clave[palabra] = count
                
                # Filtrar palabras con ocurrencias
                palabras_filtradas = {k: v for k, v in palabras_clave.items() if v > 0}
                
                if palabras_filtradas:
                    palabras_df = pd.DataFrame(list(palabras_filtradas.items()), columns=['Palabra', 'Frecuencia'])
                    palabras_df = palabras_df.sort_values('Frecuencia', ascending=False)
                    
                    fig_palabras = px.bar(
                        palabras_df,
                        x='Palabra',
                        y='Frecuencia',
                        title='Frecuencia de Términos en Observaciones',
                        color='Frecuencia',
                        color_continuous_scale='Viridis'
                    )
                    st.plotly_chart(fig_palabras, use_container_width=True)
                    
                    # Mostrar tabla de frecuencias
                    st.dataframe(palabras_df, use_container_width=True, hide_index=True)
                else:
                    st.info("No se encontraron palabras clave en las observaciones")
            
            st.divider()
            
            # ============================================
            # ANÁLISIS DE TIEMPOS
            # ============================================
            st.header("Análisis de Tiempos de Resolución")
            
            col1, col2 = st.columns(2)
            
            with col1:
                # Distribución de tiempos
                fig_hist = px.histogram(
                    df_filtrado,
                    x='Dias/Horas Transcurridas',
                    nbins=15,
                    title='Distribución de Tiempos de Resolución',
                    labels={'Dias/Horas Transcurridas': 'Días'},
                    color_discrete_sequence=['#2E86AB']
                )
                fig_hist.update_layout(
                    xaxis_title="Días",
                    yaxis_title="Cantidad de Tickets"
                )
                st.plotly_chart(fig_hist, use_container_width=True)
            
            with col2:
                # Estadísticas de tiempo
                stats_tiempo = pd.DataFrame({
                    'Métrica': ['Mínimo', 'Máximo', 'Promedio', 'Mediana', 'Total días'],
                    'Valor': [
                        f"{df_filtrado['Dias/Horas Transcurridas'].min():.1f} días",
                        f"{df_filtrado['Dias/Horas Transcurridas'].max():.1f} días",
                        f"{df_filtrado['Dias/Horas Transcurridas'].mean():.1f} días",
                        f"{df_filtrado['Dias/Horas Transcurridas'].median():.1f} días",
                        f"{df_filtrado['Dias/Horas Transcurridas'].sum():.1f} días"
                    ]
                })
                
                fig_stats = go.Figure(data=[go.Table(
                    header=dict(values=['Métrica', 'Valor'],
                               fill_color='paleturquoise',
                               align='left'),
                    cells=dict(values=[stats_tiempo['Métrica'], stats_tiempo['Valor']],
                              fill_color='lavender',
                              align='left'))
                ])
                fig_stats.update_layout(title='Estadísticas de Tiempo')
                st.plotly_chart(fig_stats, use_container_width=True)
            
            st.divider()
            
            # ============================================
            # DATOS COMPLETOS
            # ============================================
            with st.expander("Ver todos los datos"):
                # Formatear para mostrar
                df_display = df_filtrado.copy()
                if 'Fecha de creación' in df_display.columns:
                    df_display['Fecha de creación'] = df_display['Fecha de creación'].dt.strftime('%Y-%m-%d %H:%M')
                if 'Fecha de Cierre' in df_display.columns:
                    df_display['Fecha de Cierre'] = df_display['Fecha de Cierre'].dt.strftime('%Y-%m-%d %H:%M')
                if 'Dias/Horas Transcurridas' in df_display.columns:
                    df_display['Dias/Horas Transcurridas'] = df_display['Dias/Horas Transcurridas'].round(2)
                
                st.dataframe(df_display, use_container_width=True)
                
                # Botón para descargar
                csv = df_filtrado.to_csv(index=False).encode('utf-8')
                st.download_button(
                    label="📥 Descargar datos filtrados (CSV)",
                    data=csv,
                    file_name=f"tickets_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                    mime="text/csv"
                )
        else:
            st.warning("No hay datos después de aplicar los filtros.")
    
    elif df is not None and df.empty:
        st.warning("El archivo está vacío.")

else:
    st.info("Por favor, sube un archivo para comenzar el análisis")

# Después de las métricas principales (después de st.divider()), agregar:

# ============================================
# ANÁLISIS DE TIEMPOS DE RESOLUCIÓN DETALLADO
# ============================================
st.header("Análisis de Tiempos de Resolución Detallado")

col1, col2, col3, col4 = st.columns(4)

with col1:
    # Tickets cerrados en menos de 2 horas
    tickets_menos_2h = len(df_filtrado[df_filtrado['Dias/Horas Transcurridas'] < (2/24)])
    st.metric(
        "✅ < 2 horas", 
        tickets_menos_2h,
        f"{tickets_menos_2h/len(df_filtrado)*100:.1f}%" if len(df_filtrado) > 0 else "0%"
    )

with col2:
    # Tickets cerrados entre 2 y 3 horas
    tickets_2a3h = len(df_filtrado[
        (df_filtrado['Dias/Horas Transcurridas'] >= (2/24)) & 
        (df_filtrado['Dias/Horas Transcurridas'] < (3/24))
    ])
    st.metric(
        "🟡 2 - 3 horas", 
        tickets_2a3h,
        f"{tickets_2a3h/len(df_filtrado)*100:.1f}%" if len(df_filtrado) > 0 else "0%"
    )

with col3:
    # Tickets cerrados en más de 3 horas
    tickets_mas_3h = len(df_filtrado[df_filtrado['Dias/Horas Transcurridas'] >= (3/24)])
    st.metric(
        "🔴 > 3 horas", 
        tickets_mas_3h,
        f"{tickets_mas_3h/len(df_filtrado)*100:.1f}%" if len(df_filtrado) > 0 else "0%"
    )

with col4:
    # Tickets en espera (si hay columna de estatus)
    if 'Estatus' in df.columns:
        tickets_espera = len(df_filtrado[
            df_filtrado['Estatus'].str.upper().str.contains('ESPERA|PENDIENTE|EN PROCESO', na=False)
        ])
        st.metric(
            "⏳ En espera", 
            tickets_espera,
            f"{tickets_espera/len(df_filtrado)*100:.1f}%" if len(df_filtrado) > 0 else "0%"
        )
    else:
        st.metric("⏳ En espera", "N/A")

# Gráfico de distribución de tiempos
st.subheader("Distribución de Tickets por Tiempo de Resolución")

# Crear categorías de tiempo
categorias_tiempo = []
for tiempo in df_filtrado['Dias/Horas Transcurridas']:
    if tiempo < (2/24):
        categorias_tiempo.append('Menos de 2 horas')
    elif tiempo < (3/24):
        categorias_tiempo.append('2 - 3 horas')
    else:
        categorias_tiempo.append('Más de 3 horas')

df_tiempos = pd.DataFrame({
    'Categoría': categorias_tiempo,
    'Cantidad': 1
}).groupby('Categoría').count().reset_index()

# Ordenar categorías
orden_categorias = ['Menos de 2 horas', '2 - 3 horas', 'Más de 3 horas']
df_tiempos['Categoría'] = pd.Categorical(df_tiempos['Categoría'], categories=orden_categorias, ordered=True)
df_tiempos = df_tiempos.sort_values('Categoría')

col1, col2 = st.columns(2)

with col1:
    fig_tiempos_cat = px.bar(
        df_tiempos,
        x='Categoría',
        y='Cantidad',
        title='Tickets por Categoría de Tiempo',
        color='Categoría',
        color_discrete_map={
            'Menos de 2 horas': '#2ECC71',
            '2 - 3 horas': '#F1C40F',
            'Más de 3 horas': '#E74C3C'
        },
        text='Cantidad'
    )
    fig_tiempos_cat.update_traces(textposition='outside')
    fig_tiempos_cat.update_layout(showlegend=False)
    st.plotly_chart(fig_tiempos_cat, use_container_width=True)

with col2:
    fig_tiempos_pie = px.pie(
        df_tiempos,
        values='Cantidad',
        names='Categoría',
        title='Distribución Porcentual de Tiempos',
        color='Categoría',
        color_discrete_map={
            'Menos de 2 horas': '#2ECC71',
            '2 - 3 horas': '#F1C40F',
            'Más de 3 horas': '#E74C3C'
        }
    )
    fig_tiempos_pie.update_traces(textposition='inside', textinfo='percent+label')
    st.plotly_chart(fig_tiempos_pie, use_container_width=True)

st.divider()

# ============================================
# ANÁLISIS POR DEPARTAMENTO Y USUARIO FINAL
# ============================================
st.header("Análisis por Departamento y Usuario Final")

# Verificar si existen las columnas necesarias
if 'Departamento' not in df.columns:
    # Si no existe, crear una columna de ejemplo o buscar alternativas
    if 'Usuario asignado' in df.columns:
        # Podemos inferir departamentos de los usuarios o crear una columna genérica
        st.info("No se encontró columna 'Departamento'. Usando 'Usuario asignado' como referencia.")
        df['Departamento'] = df['Usuario asignado'].apply(lambda x: f"Depto {hash(x) % 5 + 1}" if pd.notna(x) else "Sin departamento")

if 'Usuario Final' not in df.columns:
    # Buscar posibles nombres alternativos para usuario final
    posibles_nombres = ['cliente', 'usuario final', 'solicitante', 'reporta', 'creado por']
    encontrado = False
    for col in df.columns:
        if any(nombre in col.lower() for nombre in posibles_nombres):
            df['Usuario final'] = df[col]
            encontrado = True
            break
    
    if not encontrado:
        # Si no se encuentra, crear una columna genérica o usar datos existentes
        st.info("No se encontró columna de 'Usuario Final'. Se mostrarán datos genéricos.")
        df['Usuario Final'] = ['Usuario ' + str(i) for i in range(1, len(df) + 1)]

col1, col2 = st.columns(2)

with col1:
    # Distribución por departamento
    st.subheader("Tickets por Departamento")
    
    if 'Departamento' in df.columns:
        deptos_count = df_filtrado['Departamento'].value_counts().reset_index()
        deptos_count.columns = ['Departamento', 'Cantidad']
        
        if not deptos_count.empty:
            fig_deptos = px.bar(
                deptos_count.head(10),
                x='Departamento',
                y='Cantidad',
                title='Top 10 Departamentos',
                color='Cantidad',
                color_continuous_scale='Viridis',
                text='Cantidad'
            )
            fig_deptos.update_traces(textposition='outside')
            st.plotly_chart(fig_deptos, use_container_width=True)
            
            # Tabla de departamentos
            st.dataframe(deptos_count, use_container_width=True, hide_index=True)
    else:
        st.warning("No hay datos de departamentos disponibles")

with col2:
    # Distribución por usuario final
    st.subheader("Tickets por Usuario Final")
    
    if 'Usuario final' in df.columns:
        usuarios_final_count = df_filtrado['Usuario final'].value_counts().reset_index()
        usuarios_final_count.columns = ['Usuario Final', 'Cantidad']
        
        if not usuarios_final_count.empty:
            fig_usuarios = px.bar(
                usuarios_final_count.head(10),
                x='Usuario Final',
                y='Cantidad',
                title='Top 10 Usuarios Finales',
                color='Cantidad',
                color_continuous_scale='Plasma',
                text='Cantidad'
            )
            fig_usuarios.update_traces(textposition='outside')
            st.plotly_chart(fig_usuarios, use_container_width=True)
            
            # Tabla de usuarios finales
            st.dataframe(usuarios_final_count, use_container_width=True, hide_index=True)
    else:
        st.warning("No hay datos de usuarios finales disponibles")

st.divider()

# ============================================
# ANÁLISIS TEMPORAL (Tickets por Mes)
# ============================================
st.header("Análisis Temporal")

if 'Fecha de creación' in df.columns and not df_filtrado['Fecha de creación'].isna().all():
    
    # Crear columna de mes-año
    df_filtrado['Mes-Año'] = df_filtrado['Fecha de creación'].dt.to_period('M').astype(str)
    
    # Tickets por mes
    tickets_por_mes = df_filtrado.groupby('Mes-Año').size().reset_index(name='Cantidad')
    tickets_por_mes = tickets_por_mes.sort_values('Mes-Año')
    
    col1, col2 = st.columns(2)
    
    with col1:
        # Gráfico de línea temporal
        fig_mes_linea = px.line(
            tickets_por_mes,
            x='Mes-Año',
            y='Cantidad',
            title='Evolución de Tickets por Mes',
            markers=True,
            line_shape='linear'
        )
        fig_mes_linea.update_traces(line_color='#2E86AB', line_width=3, marker_size=8)
        fig_mes_linea.update_layout(
            xaxis_title="Mes",
            yaxis_title="Cantidad de Tickets",
            xaxis_tickangle=-45
        )
        st.plotly_chart(fig_mes_linea, use_container_width=True)
    
    with col2:
        # Gráfico de barras por mes
        fig_mes_barras = px.bar(
            tickets_por_mes,
            x='Mes-Año',
            y='Cantidad',
            title='Tickets por Mes',
            color='Cantidad',
            color_continuous_scale='Viridis',
            text='Cantidad'
        )
        fig_mes_barras.update_traces(textposition='outside')
        fig_mes_barras.update_layout(
            xaxis_title="Mes",
            yaxis_title="Cantidad de Tickets",
            xaxis_tickangle=-45,
            showlegend=False
        )
        st.plotly_chart(fig_mes_barras, use_container_width=True)
    
    # Estadísticas mensuales
    st.subheader("Estadísticas Mensuales")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        promedio_mensual = tickets_por_mes['Cantidad'].mean()
        st.metric("Promedio mensual", f"{promedio_mensual:.1f}")
    
    with col2:
        max_mensual = tickets_por_mes['Cantidad'].max()
        mes_max = tickets_por_mes.loc[tickets_por_mes['Cantidad'].idxmax(), 'Mes-Año']
        st.metric("Máximo mensual", f"{max_mensual}", f"en {mes_max}")
    
    with col3:
        min_mensual = tickets_por_mes['Cantidad'].min()
        mes_min = tickets_por_mes.loc[tickets_por_mes['Cantidad'].idxmin(), 'Mes-Año']
        st.metric("Mínimo mensual", f"{min_mensual}", f"en {mes_min}")
    
    with col4:
        total_periodo = tickets_por_mes['Cantidad'].sum()
        meses_analizados = len(tickets_por_mes)
        st.metric("Total período", f"{total_periodo}", f"en {meses_analizados} meses")
    
    # Mostrar tabla de tickets por mes
    with st.expander("Ver detalle mensual"):
        # Agregar tiempo promedio por mes
        tiempo_promedio_mes = df_filtrado.groupby('Mes-Año')['Dias/Horas Transcurridas'].mean().round(2).reset_index()
        tiempo_promedio_mes.columns = ['Mes-Año', 'Tiempo Promedio (días)']
        
        detalle_mensual = tickets_por_mes.merge(tiempo_promedio_mes, on='Mes-Año', how='left')
        detalle_mensual = detalle_mensual.sort_values('Mes-Año')
        
        st.dataframe(detalle_mensual, use_container_width=True, hide_index=True)
        
        # Gráfico comparativo
        fig_comparativo = go.Figure()
        fig_comparativo.add_trace(go.Bar(
            x=detalle_mensual['Mes-Año'],
            y=detalle_mensual['Cantidad'],
            name='Cantidad Tickets',
            marker_color='#2E86AB',
            yaxis='y'
        ))
        fig_comparativo.add_trace(go.Scatter(
            x=detalle_mensual['Mes-Año'],
            y=detalle_mensual['Tiempo Promedio (días)'],
            name='Tiempo Promedio',
            marker_color='#E74C3C',
            yaxis='y2',
            mode='lines+markers'
        ))
        
        fig_comparativo.update_layout(
            title='Comparativo: Cantidad vs Tiempo Promedio por Mes',
            xaxis=dict(title='Mes'),
            yaxis=dict(title='Cantidad Tickets', side='left'),
            yaxis2=dict(
                title='Tiempo Promedio (días)',
                side='right',
                overlaying='y',
                showgrid=False
            ),
            legend=dict(x=0.01, y=0.99)
        )
        
        st.plotly_chart(fig_comparativo, use_container_width=True)

else:
    st.warning("No hay datos de fechas disponibles para análisis temporal")

# ============================================
# ANÁLISIS POR DÍA DE LA SEMANA
# ============================================
st.header("Análisis por Día de la Semana")

if 'Fecha de creación' in df.columns and not df_filtrado['Fecha de creación'].isna().all():
    
    # Crear columna de día de la semana para creación
    df_filtrado['Dia_Creacion'] = df_filtrado['Fecha de creación'].dt.day_name()
    df_filtrado['Num_Dia_Creacion'] = df_filtrado['Fecha de creación'].dt.dayofweek  # 0=Lunes, 6=Domingo
    
    # Diccionario para traducción
    traduccion_dias = {
        'Monday': 'Lunes', 'Tuesday': 'Martes', 'Wednesday': 'Miércoles',
        'Thursday': 'Jueves', 'Friday': 'Viernes', 'Saturday': 'Sábado', 'Sunday': 'Domingo'
    }
    
    # Traducir días
    df_filtrado['Dia_Creacion_Esp'] = df_filtrado['Dia_Creacion'].map(traduccion_dias)
    
    # Tickets por día de creación (usando el día traducido)
    tickets_por_dia_creacion = df_filtrado.groupby(['Dia_Creacion_Esp', 'Num_Dia_Creacion']).size().reset_index(name='Cantidad')
    tickets_por_dia_creacion = tickets_por_dia_creacion.sort_values('Num_Dia_Creacion')
    
    # Análisis de resolución (si existe fecha de cierre)
    if 'Fecha de Cierre' in df.columns and not df_filtrado['Fecha de Cierre'].isna().all():
        df_filtrado['Dia_Resolucion'] = df_filtrado['Fecha de Cierre'].dt.day_name()
        df_filtrado['Num_Dia_Resolucion'] = df_filtrado['Fecha de Cierre'].dt.dayofweek
        df_filtrado['Dia_Resolucion_Esp'] = df_filtrado['Dia_Resolucion'].map(traduccion_dias)
        
        tickets_por_dia_resolucion = df_filtrado.groupby(['Dia_Resolucion_Esp', 'Num_Dia_Resolucion']).size().reset_index(name='Cantidad')
        tickets_por_dia_resolucion = tickets_por_dia_resolucion.sort_values('Num_Dia_Resolucion')
    
    col1, col2 = st.columns(2)
    
    with col1:
        # Día con más tickets creados
        if not tickets_por_dia_creacion.empty:
            idx_max = tickets_por_dia_creacion['Cantidad'].idxmax()
            dia_max_creacion = tickets_por_dia_creacion.loc[idx_max, 'Dia_Creacion_Esp']
            cant_max_creacion = tickets_por_dia_creacion.loc[idx_max, 'Cantidad']
            
            st.subheader("📊 Tickets Creados por Día")
            
            # Métrica del día con más creación
            st.metric(
                "Día con más creación",
                f"{dia_max_creacion}",
                f"{cant_max_creacion} tickets"
            )
            
            # Gráfico de barras para creación
            fig_dias_creacion = px.bar(
                tickets_por_dia_creacion,
                x='Dia_Creacion_Esp',
                y='Cantidad',
                title='Tickets Creados por Día de la Semana',
                color='Cantidad',
                color_continuous_scale='Viridis',
                text='Cantidad',
                category_orders={'Dia_Creacion_Esp': ['Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes', 'Sábado', 'Domingo']}
            )
            fig_dias_creacion.update_traces(textposition='outside')
            fig_dias_creacion.update_layout(
                xaxis_title="Día de la Semana",
                yaxis_title="Cantidad de Tickets",
                showlegend=False
            )
            st.plotly_chart(fig_dias_creacion, use_container_width=True)
            
            # Estadísticas de creación
            col_est1, col_est2, col_est3 = st.columns(3)
            with col_est1:
                st.metric("Promedio diario", f"{tickets_por_dia_creacion['Cantidad'].mean():.1f}")
            with col_est2:
                st.metric("Día más activo", f"{cant_max_creacion}")
            with col_est3:
                st.metric("Día menos activo", f"{tickets_por_dia_creacion['Cantidad'].min()}")
    
    with col2:
        if 'Fecha de Cierre' in df.columns and not df_filtrado['Fecha de Cierre'].isna().all() and not tickets_por_dia_resolucion.empty:
            # Día con más tickets resueltos
            idx_max_res = tickets_por_dia_resolucion['Cantidad'].idxmax()
            dia_max_resolucion = tickets_por_dia_resolucion.loc[idx_max_res, 'Dia_Resolucion_Esp']
            cant_max_resolucion = tickets_por_dia_resolucion.loc[idx_max_res, 'Cantidad']
            
            st.subheader("✅ Tickets Resueltos por Día")
            
            # Métrica del día con más resolución
            st.metric(
                "Día con más resolución",
                f"{dia_max_resolucion}",
                f"{cant_max_resolucion} tickets"
            )
            
            # Gráfico de barras para resolución
            fig_dias_resolucion = px.bar(
                tickets_por_dia_resolucion,
                x='Dia_Resolucion_Esp',
                y='Cantidad',
                title='Tickets Resueltos por Día de la Semana',
                color='Cantidad',
                color_continuous_scale='Plasma',
                text='Cantidad',
                category_orders={'Dia_Resolucion_Esp': ['Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes', 'Sábado', 'Domingo']}
            )
            fig_dias_resolucion.update_traces(textposition='outside')
            fig_dias_resolucion.update_layout(
                xaxis_title="Día de la Semana",
                yaxis_title="Cantidad de Tickets",
                showlegend=False
            )
            st.plotly_chart(fig_dias_resolucion, use_container_width=True)
            
            # Estadísticas de resolución
            col_est1, col_est2, col_est3 = st.columns(3)
            with col_est1:
                st.metric("Promedio diario", f"{tickets_por_dia_resolucion['Cantidad'].mean():.1f}")
            with col_est2:
                st.metric("Día más activo", f"{cant_max_resolucion}")
            with col_est3:
                st.metric("Día menos activo", f"{tickets_por_dia_resolucion['Cantidad'].min()}")
        else:
            st.info("No hay datos de fecha de cierre para analizar resolución por día")
    
    # Análisis comparativo (si tenemos ambas fechas)
    if 'Fecha de Cierre' in df.columns and not df_filtrado['Fecha de Cierre'].isna().all():
        if not tickets_por_dia_creacion.empty and not tickets_por_dia_resolucion.empty:
            st.subheader("📈 Comparativo: Creación vs Resolución por Día")
            
            # Preparar datos para comparación
            comparativo_dias = pd.merge(
                tickets_por_dia_creacion[['Dia_Creacion_Esp', 'Cantidad']],
                tickets_por_dia_resolucion[['Dia_Resolucion_Esp', 'Cantidad']],
                left_on='Dia_Creacion_Esp',
                right_on='Dia_Resolucion_Esp',
                suffixes=('_creados', '_resueltos')
            )
            
            # Ordenar por día de la semana
            orden_dias_es = ['Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes', 'Sábado', 'Domingo']
            comparativo_dias['Dia_Creacion_Esp'] = pd.Categorical(comparativo_dias['Dia_Creacion_Esp'], categories=orden_dias_es, ordered=True)
            comparativo_dias = comparativo_dias.sort_values('Dia_Creacion_Esp')
            
            # Gráfico comparativo
            fig_comparativo_dias = go.Figure()
            
            fig_comparativo_dias.add_trace(go.Bar(
                name='Creados',
                x=comparativo_dias['Dia_Creacion_Esp'],
                y=comparativo_dias['Cantidad_creados'],
                marker_color='#2E86AB',
                text=comparativo_dias['Cantidad_creados'],
                textposition='outside'
            ))
            
            fig_comparativo_dias.add_trace(go.Bar(
                name='Resueltos',
                x=comparativo_dias['Dia_Creacion_Esp'],
                y=comparativo_dias['Cantidad_resueltos'],
                marker_color='#E74C3C',
                text=comparativo_dias['Cantidad_resueltos'],
                textposition='outside'
            ))
            
            fig_comparativo_dias.update_layout(
                title='Comparativo de Tickets Creados vs Resueltos por Día',
                xaxis_title="Día de la Semana",
                yaxis_title="Cantidad de Tickets",
                barmode='group',
                xaxis_tickangle=-45
            )
            
            st.plotly_chart(fig_comparativo_dias, use_container_width=True)
    
    # Tabla resumen por día
    with st.expander("Ver detalle por día de la semana"):
        if 'Fecha de Cierre' in df.columns and not df_filtrado['Fecha de Cierre'].isna().all():
            if not tickets_por_dia_creacion.empty and not tickets_por_dia_resolucion.empty:
                # Resumen completo
                resumen_dias = pd.merge(
                    tickets_por_dia_creacion[['Dia_Creacion_Esp', 'Cantidad']],
                    tickets_por_dia_resolucion[['Dia_Resolucion_Esp', 'Cantidad']],
                    left_on='Dia_Creacion_Esp',
                    right_on='Dia_Resolucion_Esp',
                    suffixes=('_creados', '_resueltos')
                )
                
                # Calcular tiempo promedio por día de creación
                tiempo_promedio_creacion = df_filtrado.groupby('Dia_Creacion_Esp')['Dias/Horas Transcurridas'].mean().round(2).reset_index()
                tiempo_promedio_creacion.columns = ['Dia_Creacion_Esp', 'Tiempo Promedio (días)']
                
                resumen_dias = resumen_dias.merge(tiempo_promedio_creacion, on='Dia_Creacion_Esp', how='left')
                
                # Ordenar
                resumen_dias['Dia_Creacion_Esp'] = pd.Categorical(resumen_dias['Dia_Creacion_Esp'], categories=orden_dias_es, ordered=True)
                resumen_dias = resumen_dias.sort_values('Dia_Creacion_Esp')
                resumen_dias = resumen_dias.drop('Dia_Resolucion_Esp', axis=1)
                
                st.dataframe(resumen_dias, use_container_width=True, hide_index=True)
        else:
            # Solo datos de creación
            if not tickets_por_dia_creacion.empty:
                resumen_dias = tickets_por_dia_creacion[['Dia_Creacion_Esp', 'Cantidad']].copy()
                
                # Calcular tiempo promedio por día de creación
                tiempo_promedio_creacion = df_filtrado.groupby('Dia_Creacion_Esp')['Dias/Horas Transcurridas'].mean().round(2).reset_index()
                tiempo_promedio_creacion.columns = ['Dia_Creacion_Esp', 'Tiempo Promedio (días)']
                
                resumen_dias = resumen_dias.merge(tiempo_promedio_creacion, on='Dia_Creacion_Esp', how='left')
                
                # Ordenar
                resumen_dias['Dia_Creacion_Esp'] = pd.Categorical(resumen_dias['Dia_Creacion_Esp'], categories=orden_dias_es, ordered=True)
                resumen_dias = resumen_dias.sort_values('Dia_Creacion_Esp')
                
                st.dataframe(resumen_dias, use_container_width=True, hide_index=True)

else:
    st.warning("No hay datos de fechas disponibles para análisis por día de la semana")

st.divider()

# ============================================
# ANÁLISIS DE SEMÁFORO DE TIEMPOS
# ============================================
if 'Dias/Horas Transcurridas' in df_filtrado.columns:
    st.header("Semáforo de Tiempos de Resolución")

    def asignar_semaforo(dias):
        if dias < 2 / 24:  # Menor a 2 horas
            return '🟢 Verde'
        elif 4 / 24 <= dias <= 1:  # Entre 4 y 24 horas
            return '🟡 Amarillo'
        elif dias > 1:  # Mayor a 24 horas
            return '🔴 Rojo'
        return '⚪ Sin datos'

    df_filtrado['Semáforo'] = df_filtrado['Dias/Horas Transcurridas'].apply(asignar_semaforo)

    semaforo_resumen = df_filtrado['Semáforo'].value_counts().reset_index()
    semaforo_resumen.columns = ['Semáforo', 'Cantidad']

    fig_semaforo = px.bar(
        semaforo_resumen,
        x='Semáforo',
        y='Cantidad',
        title='Distribución del Semáforo de Tiempos',
        color='Semáforo',
        text='Cantidad',
        color_discrete_map={
            '🟢 Verde': 'green',
            '🟡 Amarillo': 'yellow',
            '🔴 Rojo': 'red',
            '⚪ Sin datos': 'gray'
        }
    )
    fig_semaforo.update_traces(textposition='outside')
    st.plotly_chart(fig_semaforo, use_container_width=True)

    # Mostrar tabla detallada
    st.dataframe(df_filtrado[['Usuario asignado', 'Dias/Horas Transcurridas', 'Semáforo']], use_container_width=True)