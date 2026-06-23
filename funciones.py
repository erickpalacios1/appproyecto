import sympy as sp
import numpy as np

MAX_NUM = 1_000_000  

def validar_expresion(texto, vars_permitidas=None):
    if vars_permitidas is None:
        vars_permitidas = {'x', 'y'}
    texto = texto.strip()
    if not texto:
        return False, "Por favor ingrese una función.", None
    try:
        expr = sp.sympify(texto, locals={'e': sp.E, 'pi': sp.pi}, evaluate=True)
    except Exception:
        return False, (
            "Función no válida. Verifique la sintaxis: use ** para potencias (ej: x**2), "
            "* para multiplicación (ej: 3*x), y funciones como sin(x), cos(x), log(x), sqrt(x)."
        ), None
    symbols_in_expr = {str(s) for s in expr.free_symbols}
    invalid_symbols = symbols_in_expr - vars_permitidas
    if invalid_symbols:
        return False, (
            f"La función contiene letras/variables no permitidas: '{', '.join(sorted(invalid_symbols))}'. "
            f"Solo se permiten las variables: {', '.join(sorted(vars_permitidas))}."
        ), None
    try:
        for n in expr.atoms(sp.Number):
            if n.is_finite and abs(float(n)) > MAX_NUM:
                return False, (
                    f"Los coeficientes numéricos no deben exceder {MAX_NUM:,}. "
                    "Ingrese valores más razonables."
                ), None
    except Exception:
        pass
    return True, "", expr


def validar_limite(valor, nombre):
    
    try:
        f = float(valor)
    except Exception:
        return False, f"El {nombre} debe ser un número válido."
    if not np.isfinite(f):
        return False, f"El {nombre} no puede ser infinito."
    if abs(f) > MAX_NUM:
        return False, f"El {nombre} no debe exceder ±{MAX_NUM:,}."
    return True, ""


def calcular_derivadas(funcion, x):
    
    primera_derivada = sp.diff(funcion, x)
    resultado_solve = sp.solve(primera_derivada, x)
    if isinstance(resultado_solve, list):
        puntos_criticos_raw = resultado_solve
        solve_fue_lista = True
    else:
        puntos_criticos_raw = []
        solve_fue_lista = False
    puntos_criticos = [p for p in puntos_criticos_raw if p.is_real is not False]
    segunda_derivada = sp.diff(primera_derivada, x)
    return primera_derivada, segunda_derivada, puntos_criticos, solve_fue_lista


def clasificar_punto_critico(segunda_derivada, punto, x):
   
    valor = segunda_derivada.subs(x, punto)
    if valor > 0:
        return "Mínimo", valor
    elif valor < 0:
        return "Máximo", valor
    else:
        return "Indeterminado", valor


def preparar_datos_grafica_derivada(funcion, primera_derivada, puntos_criticos, x):
   
    puntos_float = []
    for p in puntos_criticos:
        try:
            puntos_float.append(float(sp.N(p)))
        except Exception:
            pass

    if puntos_float:
        x_center = sum(puntos_float) / len(puntos_float)
        spread = max((abs(p - x_center) for p in puntos_float), default=0) + 1
        x_rng = max(spread * 2, 5.0)
    else:
        x_center, x_rng = 0.0, 5.0

    x_vals = np.linspace(x_center - x_rng, x_center + x_rng, 600)

    f_num = sp.lambdify(x, funcion, modules=['numpy'])
    df_num = sp.lambdify(x, primera_derivada, modules=['numpy'])

    raw_f = np.array(f_num(x_vals), dtype=float)
    raw_df = np.array(df_num(x_vals), dtype=float)
    y_f = np.where(np.isfinite(raw_f), raw_f, np.nan)
    y_df = np.where(np.isfinite(raw_df), raw_df, np.nan)

    todos = np.concatenate([y_f[np.isfinite(y_f)], y_df[np.isfinite(y_df)]])
    if len(todos) > 0:
        p5, p95 = np.percentile(todos, 5), np.percentile(todos, 95)
        y_lim = max(max(abs(p5), abs(p95)) * 1.4, 1.0)
    else:
        y_lim = 10.0

    puntos_y = []
    for pf in puntos_float:
        try:
            puntos_y.append(float(sp.N(funcion.subs(x, pf))))
        except Exception:
            puntos_y.append(None)

    return {
        'x_vals': x_vals,
        'y_f': y_f,
        'y_df': y_df,
        'y_lim': y_lim,
        'puntos_float': puntos_float,
        'puntos_y': puntos_y,
    }



def calcular_integral_definida(expr, var, inferior, superior):
    
    antiderivada = sp.integrate(expr, var)
    val_sup = antiderivada.subs(var, superior)
    val_inf = antiderivada.subs(var, inferior)
    resultado = sp.simplify(val_sup - val_inf)
    return antiderivada, val_sup, val_inf, resultado


def validar_resultado_integral(resultado):
   
    if resultado.has(sp.zoo) or resultado.has(sp.nan):
        return False, (
            "La integral no tiene solución finita en el intervalo dado. "
            "La función tiene una singularidad (división por cero, logaritmo de cero, etc.) "
            "dentro del intervalo de integración."
        ), None
    if not resultado.is_real:
        return False, (
            "El resultado de la integral es un número complejo, no real. "
            "Verifique que la función esté definida y sea real en todo el intervalo dado."
        ), None
    try:
        resultado_float = float(resultado)
    except Exception:
        return False, (
            "No se pudo evaluar numéricamente la integral. "
            "La función puede no tener antiderivada elemental en este intervalo."
        ), None
    if not np.isfinite(resultado_float):
        return False, (
            "La integral diverge (resultado infinito). "
            "La función tiene una singularidad no integrable en el intervalo dado."
        ), None
    return True, "", resultado_float


def preparar_datos_grafica_integral(expr, var, inferior, superior):
    
    f_num = sp.lambdify(var, expr, "numpy")
    margen = abs(superior - inferior) * 0.5 if superior != inferior else 1.0
    x_vals = np.linspace(float(inferior) - margen, float(superior) + margen, 600)

    try:
        y_vals = f_num(x_vals).astype(float)
    except Exception:
        y_vals = np.array([float(f_num(v)) for v in x_vals])

    x_fill = np.linspace(float(inferior), float(superior), 600)
    try:
        y_fill = f_num(x_fill).astype(float)
    except Exception:
        y_fill = np.array([float(f_num(v)) for v in x_fill])

    return {
        'x_vals': x_vals,
        'y_vals': y_vals,
        'x_fill': x_fill,
        'y_fill': y_fill,
    }