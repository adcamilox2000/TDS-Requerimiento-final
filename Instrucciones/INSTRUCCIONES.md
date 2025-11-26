# INSTRUCCIONES DE INSTALACIÓN Y EJECUCIÓN

## 📦 Instalación

### 1. Instalar Python


# En Windows: Descargar de python.org


### 2. Instalar Dependencias de Python
```bash
pip install numpy matplotlib
pip install numpy matplotlib --user
```

### 3. Verificar Instalación

python test_model.py


## 🚀 Ejecución

### Opción 1: Simulación Simple con Visualización

# Salón de clases (30 personas, 10 mesas, 2 salidas)
python run_simulation.py --scenario classroom

# Restaurante (109 personas, 18 mesas, 2 salidas)
python run_simulation.py --scenario restaurant


## ⚙️ Parámetros del Modelo

### En el Código
Puedes modificar estos parámetros en `evacuation_ca.py`:

- `MOORE_NEIGHBORHOOD`: Vecindario de movimiento
- `stuck_threshold`: Pasos sin movimiento para volverse impaciente (default: 5)
- `max_steps`: Número máximo de pasos (default: 1000)

### Tamaños de Grilla
- Cada celda = 0.5m × 0.5m
- Velocidad = 1.0 m/s (0.5m por paso)
- Δt = 0.5 segundos por paso

## 📈 Análisis de Resultados

### Métricas Importantes

1. **Tiempo de Evacuación**
   - Menor es mejor
   - Depende de: número de salidas, ancho, posición, obstáculos

2. **Distribución de Uso de Salidas**
   - Ideal: Uso equilibrado entre salidas
   - Indica si el modelo balancea correctamente la carga

3. **Efecto "Faster-is-Slower"**
   - A velocidades muy altas, el tiempo puede AUMENTAR
   - Causado por mayor congestión y bloqueos

### Comparar Configuraciones

```bash
# Ejecutar experimentos
python run_simulation.py --experiments

# Los resultados en experiment_results.json muestran:
# - Tiempo promedio de evacuación
# - Desviación estándar
# - Uso de salidas
```

## 📚 Documentación Adicional

- **README.md**: Visión general del proyecto
- **Proyecto_Automatas_Celulares_Evacuacion.docx**: Documento completo del proyecto
- **evacuation_ca.py**: Código fuente documentado
## 💡 Consejos

1. **Empezar Simple**: Prueba primero con el escenario "classroom"
2. **Experimentar**: Modifica `scenarios.json` para probar diferentes configuraciones
3. **Analizar**: Ejecuta `--experiments` para obtener promedios estadísticos
4. **Visualizar**: La animación ayuda a entender el comportamiento emergente

