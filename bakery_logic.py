import numpy as np

class CalculadorCostos:
    """
    Clase que encapsula el motor matemático del proyecto.
    Utiliza NumPy para realizar operaciones de álgebra lineal de alta eficiencia.
    """
    
    def calcular_todo(self, matriz_receta, precios_insumos, precios_venta, unidades):
        # Convertimos las entradas de la interfaz en arreglos de NumPy (Matrices y Vectores)
        A = np.array(matriz_receta) # Matriz de coeficientes tecnicos (Recetas)
        B = np.array(precios_insumos).reshape(-1, 1) # Vector columna de costos de insumos

        # 1. PRODUCTO PUNTO (Cálculo de Costos Unitarios)
        # Se realiza la multiplicación matricial C = A · B
        # Cada fila de la matriz A se multiplica por el vector de precios B.
        # .flatten() convierte el resultado de matriz columna a un vector simple.
        costos_unitarios = np.dot(A, B).flatten()
        
        # 2. OPERACIÓN ESCALAR (Escenario de Inflación)
        # Primero aplicamos un escalar (1.15) al vector de precios B para aumentar un 15%.
        # Luego recalculamos el producto punto con el nuevo vector inflado.
        # Representa: A · (B * 1.15)
        costos_inflacion = np.dot(A, (B * 1.15)).flatten()

        # 3. RESTA Y MULTIPLICACIÓN DE VECTORES (Utilidades)
        ventas = np.array(precios_venta)
        # Operación elemento a elemento: Vector Ventas - Vector Costos
        utilidades_unitarias = ventas - costos_unitarios
        # Multiplicación por escalar: Se proyecta la utilidad según la cantidad simulada
        utilidades_totales = utilidades_unitarias * unidades

        # 4. MATRIZ INVERSA / PSEUDOINVERSA (Planificación)
        # Aquí resolvemos el sistema para hallar cuántas unidades producir 
        # basándonos en un presupuesto objetivo fijo.
        
        prod_opt = None
        A_calc = None
        if A.size > 0:
            try:
                # np.linalg.pinv calcula la Pseudoinversa de Moore-Penrose.
                # Se usa pinv en lugar de inv para que funcione aunque la matriz no sea cuadrada.
                A_calc = np.linalg.pinv(A)
                
                presupuesto_total = 100000
                # Creamos un vector de presupuesto distribuido equitativamente
                presupuesto_v = np.full((A.shape[0], 1), presupuesto_total / A.shape[0])
                
                # Hallamos el vector de producción óptima mediante: X = A⁺ · b
                prod_opt = np.dot(A_calc, presupuesto_v).flatten()
            except:
                # Manejo de error en caso de que la matriz sea singular o no procesable
                prod_opt = None

        # 5. MATRIZ TRANSPUESTA (Aᵀ)
        # Intercambiamos filas por columnas. 
        # Útil para reorientar la tabla de productos vs insumos.
        A_T = A.T
        
        # Operación adicional: Producto punto de la transpuesta con ventas
        costos_transpuesta = np.dot(A_T, np.array(precios_venta)).flatten()

        # Retornamos todos los resultados calculados para ser mostrados en model.py
        return (costos_unitarios, utilidades_unitarias, utilidades_totales, 
                costos_inflacion, prod_opt, A_T, costos_transpuesta, A_calc)