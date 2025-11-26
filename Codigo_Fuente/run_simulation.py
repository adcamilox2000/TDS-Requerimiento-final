"""
Script principal para ejecutar simulaciones de evacuación
"""

import argparse
import json
from evacuation_ca import (
    EvacuationCA, EvacuationVisualizer,
    create_classroom_scenario, create_restaurant_scenario
)


def run_from_config(config_file: str, scenario_name: str, visualize: bool = True):
    """Ejecuta una simulación desde un archivo de configuración"""
    with open(config_file, 'r') as f:
        config = json.load(f)
    
    if scenario_name not in config:
        print(f"Error: Escenario '{scenario_name}' no encontrado en {config_file}")
        return None
    
    scenario = config[scenario_name]
    print(f"\nCargando escenario: {scenario['name']}")
    
    # Crear autómata celular
    ca = EvacuationCA(scenario['rows'], scenario['cols'])
    
    # Añadir salidas
    for exit_info in scenario['exits']:
        positions = [tuple(pos) for pos in exit_info['positions']]
        ca.add_exit(positions, exit_info['id'])
    
    # Añadir obstáculos
    for obs in scenario['obstacles']:
        ca.add_obstacle(obs['x'], obs['y'], obs.get('width', 1), obs.get('height', 1))
    
    # Añadir peatones
    added = ca.add_pedestrians_random(scenario['pedestrians'])
    print(f"Peatones añadidos: {added}/{scenario['pedestrians']}")
    
    # Calcular campos estáticos
    ca.calculate_all_static_fields()
    
    # Ejecutar simulación
    visualizer = EvacuationVisualizer(ca)
    stats = visualizer.run_simulation(max_steps=1000, visualize=visualize)
    
    return stats


def run_comparison_experiments():
    """Ejecuta experimentos comparativos"""
    print("\n" + "="*70)
    print("EXPERIMENTOS COMPARATIVOS")
    print("="*70)
    
    scenarios = ['classroom', 'restaurant']
    results = {}
    
    for scenario in scenarios:
        print(f"\n\n--- Ejecutando escenario: {scenario.upper()} ---")
        stats_list = []
        
        # Ejecutar 10 simulaciones
        for i in range(10):
            print(f"\nEjecución {i+1}/10...")
            stats = run_from_config('scenarios.json', scenario, visualize=False)
            if stats:
                stats_list.append(stats)
        
        # Calcular promedios
        if stats_list:
            avg_time = sum(s['time_steps'] for s in stats_list) / len(stats_list)
            avg_seconds = sum(s['time_seconds'] for s in stats_list) / len(stats_list)
            
            results[scenario] = {
                'avg_time_steps': avg_time,
                'avg_time_seconds': avg_seconds,
                'runs': len(stats_list)
            }
            
            print(f"\n--- Resultados promedio para {scenario} ---")
            print(f"Tiempo promedio: {avg_time:.1f} pasos ({avg_seconds:.1f} segundos)")
    
    # Guardar resultados
    with open('/mnt/user-data/outputs/experiment_results.json', 'w') as f:
        json.dump(results, f, indent=2)
    
    print("\n" + "="*70)
    print("Resultados guardados en experiment_results.json")
    print("="*70)
    
    return results


def main():
    parser = argparse.ArgumentParser(description='Simulador de Evacuación con Autómatas Celulares')
    parser.add_argument('--scenario', type=str, default='classroom',
                       help='Nombre del escenario a simular (classroom, restaurant)')
    parser.add_argument('--config', type=str, default='scenarios.json',
                       help='Archivo de configuración')
    parser.add_argument('--no-viz', action='store_true',
                       help='Desactivar visualización')
    parser.add_argument('--experiments', action='store_true',
                       help='Ejecutar experimentos comparativos')
    
    args = parser.parse_args()
    
    print("="*70)
    print("SIMULACIÓN DE EVACUACIÓN CON AUTÓMATAS CELULARES")
    print("Basado en: Lim Eng Aik & Tan Wee Choon (2012)")
    print("="*70)
    
    if args.experiments:
        run_comparison_experiments()
    else:
        stats = run_from_config(args.config, args.scenario, visualize=not args.no_viz)
        
        if stats:
            print("\n" + "="*70)
            print("RESULTADOS DE LA EVACUACIÓN")
            print("="*70)
            print(f"Tiempo total: {stats['time_steps']} pasos ({stats['time_seconds']:.1f} segundos)")
            print(f"Peatones evacuados: {stats['evacuated']}/{stats['total_pedestrians']}")
            print("\nUso de salidas:")
            for exit_id, count in stats['exit_usage'].items():
                percentage = count/stats['total_pedestrians']*100
                print(f"  Salida {exit_id}: {count} personas ({percentage:.1f}%)")


if __name__ == "__main__":
    main()
