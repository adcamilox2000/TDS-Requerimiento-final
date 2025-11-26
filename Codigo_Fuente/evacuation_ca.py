"""
Modelo de Autómata Celular para Simulación de Evacuaciones con Obstáculos
Basado en: Lim Eng Aik & Tan Wee Choon (2012)
"""

import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.animation import FuncAnimation
import json
from typing import List, Tuple, Dict
import time

# Estados de las celdas
EMPTY = 0
PERSON = 1
OBSTACLE = 2
EXIT = -1

# Direcciones del vecindario de Moore
MOORE_NEIGHBORHOOD = [
    (-1, -1), (-1, 0), (-1, 1),
    (0, -1),           (0, 1),
    (1, -1),  (1, 0),  (1, 1)
]

# Distancias para el vecindario de Moore
MOORE_DISTANCES = {
    (-1, -1): 1.414, (-1, 0): 1.0, (-1, 1): 1.414,
    (0, -1): 1.0,                   (0, 1): 1.0,
    (1, -1): 1.414,  (1, 0): 1.0,  (1, 1): 1.414
}


class Pedestrian:
    """Representa un peatón en la simulación"""
    
    def __init__(self, x: int, y: int, ped_id: int):
        self.x = x
        self.y = y
        self.id = ped_id
        self.target_exit = None
        self.impatient = False
        self.stuck_counter = 0
        self.stuck_threshold = 5
        self.evacuated = False
        
    def get_position(self) -> Tuple[int, int]:
        return (self.x, self.y)
    
    def set_position(self, x: int, y: int):
        self.x = x
        self.y = y
        self.stuck_counter = 0
    
    def increment_stuck(self):
        self.stuck_counter += 1
        if self.stuck_counter >= self.stuck_threshold:
            self.impatient = True


class EvacuationCA:
    """Autómata Celular para Simulación de Evacuaciones"""
    
    def __init__(self, rows: int, cols: int):
        self.rows = rows
        self.cols = cols
        self.grid = np.zeros((rows, cols), dtype=int)
        self.pedestrians = []
        self.exits = []
        self.obstacles = []
        self.static_fields = {}
        self.time_step = 0
        self.evacuated_count = 0
        self.exit_usage = {}
        
    def add_exit(self, positions: List[Tuple[int, int]], exit_id: int = 0):
        """Añade una salida al modelo"""
        exit_info = {
            'id': exit_id,
            'positions': positions,
            'width': len(positions),
            'evacuated': 0
        }
        self.exits.append(exit_info)
        self.exit_usage[exit_id] = 0
        
        for pos in positions:
            if 0 <= pos[0] < self.rows and 0 <= pos[1] < self.cols:
                self.grid[pos[0], pos[1]] = EXIT
                
    def add_obstacle(self, x: int, y: int, width: int = 1, height: int = 1):
        """Añade un obstáculo rectangular"""
        for i in range(height):
            for j in range(width):
                if 0 <= x+i < self.rows and 0 <= y+j < self.cols:
                    self.grid[x+i, y+j] = OBSTACLE
                    self.obstacles.append((x+i, y+j))
    
    def add_pedestrian(self, x: int, y: int):
        """Añade un peatón en la posición especificada"""
        if 0 <= x < self.rows and 0 <= y < self.cols and self.grid[x, y] == EMPTY:
            ped_id = len(self.pedestrians)
            ped = Pedestrian(x, y, ped_id)
            self.pedestrians.append(ped)
            self.grid[x, y] = PERSON
            return True
        return False
    
    def add_pedestrians_random(self, num_pedestrians: int):
        """Añade peatones en posiciones aleatorias"""
        count = 0
        attempts = 0
        max_attempts = num_pedestrians * 100
        
        while count < num_pedestrians and attempts < max_attempts:
            x = np.random.randint(0, self.rows)
            y = np.random.randint(0, self.cols)
            if self.add_pedestrian(x, y):
                count += 1
            attempts += 1
            
        return count
    
    def calculate_static_field(self, exit_positions: List[Tuple[int, int]]) -> np.ndarray:
        """Calcula el campo estático para una salida usando el algoritmo de Varas et al."""
        field = np.full((self.rows, self.cols), 500.0)
        
        # Inicializar salidas con valor 1
        for pos in exit_positions:
            field[pos[0], pos[1]] = 1.0
        
        # BFS para calcular distancias
        queue = exit_positions.copy()
        visited = set(exit_positions)
        
        while queue:
            current = queue.pop(0)
            current_value = field[current[0], current[1]]
            
            for dx, dy in MOORE_NEIGHBORHOOD:
                nx, ny = current[0] + dx, current[1] + dy
                
                if (0 <= nx < self.rows and 0 <= ny < self.cols and 
                    (nx, ny) not in visited and self.grid[nx, ny] != OBSTACLE):
                    
                    distance = MOORE_DISTANCES[(dx, dy)]
                    new_value = current_value + distance
                    
                    if new_value < field[nx, ny]:
                        field[nx, ny] = new_value
                        queue.append((nx, ny))
                        visited.add((nx, ny))
        
        # Asignar valor alto a obstáculos
        for obs in self.obstacles:
            field[obs[0], obs[1]] = 500.0
            
        return field
    
    def calculate_all_static_fields(self):
        """Calcula campos estáticos para todas las salidas"""
        self.static_fields = {}
        for exit_info in self.exits:
            exit_id = exit_info['id']
            self.static_fields[exit_id] = self.calculate_static_field(exit_info['positions'])
    
    def calculate_dynamic_field(self, ped: Pedestrian, exit_id: int) -> float:
        """Calcula el valor dinámico del campo para un peatón y una salida"""
        static_value = self.static_fields[exit_id][ped.x, ped.y]
        
        # Contar peatones más cercanos a la salida
        closer_count = 0
        same_distance_count = 0
        
        for other_ped in self.pedestrians:
            if other_ped.evacuated or other_ped.id == ped.id:
                continue
                
            other_static = self.static_fields[exit_id][other_ped.x, other_ped.y]
            if other_static < static_value:
                closer_count += 1
            elif abs(other_static - static_value) < 0.1:
                same_distance_count += 1
        
        # Factor de distribución
        exit_width = self.exits[exit_id]['width']
        distribution_factor = (closer_count + 0.5 * same_distance_count) / max(exit_width, 1)
        
        # Probabilidades
        total_pedestrians = len([p for p in self.pedestrians if not p.evacuated])
        P1 = static_value / (static_value + 10)  # Probabilidad basada en distancia
        P2 = 1 - (closer_count / max(total_pedestrians, 1))  # Probabilidad de congestión
        
        # Combinar según estado de impaciencia
        if ped.impatient:
            P = P2
        else:
            P = P1
        
        dynamic_value = static_value + P * distribution_factor
        
        return dynamic_value
    
    def select_best_exit(self, ped: Pedestrian) -> int:
        """Selecciona la mejor salida para un peatón"""
        best_exit = 0
        min_value = float('inf')
        
        for exit_info in self.exits:
            exit_id = exit_info['id']
            value = self.calculate_dynamic_field(ped, exit_id)
            
            if value < min_value:
                min_value = value
                best_exit = exit_id
        
        return best_exit
    
    def get_best_neighbor(self, ped: Pedestrian) -> Tuple[int, int]:
        """Encuentra la mejor celda vecina para moverse"""
        if ped.target_exit is None:
            ped.target_exit = self.select_best_exit(ped)
        
        static_field = self.static_fields[ped.target_exit]
        best_pos = None
        min_value = float('inf')
        candidates = []
        
        for dx, dy in MOORE_NEIGHBORHOOD:
            nx, ny = ped.x + dx, ped.y + dy
            
            if (0 <= nx < self.rows and 0 <= ny < self.cols and 
                (self.grid[nx, ny] == EMPTY or self.grid[nx, ny] == EXIT)):
                
                value = static_field[nx, ny]
                
                if value < min_value:
                    min_value = value
                    candidates = [(nx, ny)]
                elif abs(value - min_value) < 0.01:
                    candidates.append((nx, ny))
        
        if candidates:
            best_pos = candidates[np.random.randint(len(candidates))]
        
        return best_pos
    
    def move_pedestrian(self, ped: Pedestrian) -> bool:
        """Intenta mover un peatón"""
        if ped.evacuated:
            return False
        
        next_pos = self.get_best_neighbor(ped)
        
        if next_pos is None:
            ped.increment_stuck()
            return False
        
        nx, ny = next_pos
        
        # Verificar si llegó a una salida
        if self.grid[nx, ny] == EXIT:
            self.grid[ped.x, ped.y] = EMPTY
            ped.evacuated = True
            self.evacuated_count += 1
            self.exit_usage[ped.target_exit] = self.exit_usage.get(ped.target_exit, 0) + 1
            return True
        
        # Mover a celda vacía
        if self.grid[nx, ny] == EMPTY:
            self.grid[ped.x, ped.y] = EMPTY
            self.grid[nx, ny] = PERSON
            ped.set_position(nx, ny)
            return True
        
        ped.increment_stuck()
        return False
    
    def update(self):
        """Actualiza el estado del autómata un paso de tiempo"""
        # Mezclar orden de peatones para evitar sesgos
        active_pedestrians = [p for p in self.pedestrians if not p.evacuated]
        np.random.shuffle(active_pedestrians)
        
        # Actualizar selección de salida para peatones impacientes
        for ped in active_pedestrians:
            if ped.impatient and np.random.random() < 0.3:
                ped.target_exit = self.select_best_exit(ped)
        
        # Mover peatones
        for ped in active_pedestrians:
            self.move_pedestrian(ped)
        
        self.time_step += 1
    
    def is_finished(self) -> bool:
        """Verifica si la evacuación ha terminado"""
        return self.evacuated_count == len(self.pedestrians)
    
    def get_statistics(self) -> Dict:
        """Obtiene estadísticas de la evacuación"""
        return {
            'time_steps': self.time_step,
            'time_seconds': self.time_step * 0.5,
            'total_pedestrians': len(self.pedestrians),
            'evacuated': self.evacuated_count,
            'remaining': len(self.pedestrians) - self.evacuated_count,
            'exit_usage': self.exit_usage
        }


class EvacuationVisualizer:
    """Visualizador de la simulación de evacuación"""
    
    def __init__(self, ca: EvacuationCA):
        self.ca = ca
        self.fig, self.ax = plt.subplots(figsize=(12, 8))
        self.colors = {
            EMPTY: 'white',
            PERSON: 'blue',
            OBSTACLE: 'gray',
            EXIT: 'green'
        }
        
    def draw_frame(self):
        """Dibuja un frame de la simulación"""
        self.ax.clear()
        
        # Dibujar grilla
        for i in range(self.ca.rows):
            for j in range(self.ca.cols):
                color = self.colors[self.ca.grid[i, j]]
                rect = patches.Rectangle((j, i), 1, 1, 
                                         linewidth=0.5, 
                                         edgecolor='lightgray',
                                         facecolor=color)
                self.ax.add_patch(rect)
        
        # Configurar ejes
        self.ax.set_xlim(0, self.ca.cols)
        self.ax.set_ylim(0, self.ca.rows)
        self.ax.set_aspect('equal')
        self.ax.invert_yaxis()
        
        # Información
        stats = self.ca.get_statistics()
        info_text = (f"Paso: {stats['time_steps']} | "
                    f"Tiempo: {stats['time_seconds']:.1f}s | "
                    f"Evacuados: {stats['evacuated']}/{stats['total_pedestrians']}")
        self.ax.set_title(info_text, fontsize=14, fontweight='bold')
        
        plt.tight_layout()
    
    def animate(self, max_steps=1000, interval=100):
        """Crea una animación de la evacuación"""
        def update_animation(frame):
            if not self.ca.is_finished() and self.ca.time_step < max_steps:
                self.ca.update()
            self.draw_frame()
            return []
        
        anim = FuncAnimation(self.fig, update_animation, 
                           frames=max_steps, 
                           interval=interval,
                           repeat=False)
        plt.show()
        return anim
    
    def run_simulation(self, max_steps=1000, visualize=True):
        """Ejecuta la simulación"""
        if visualize:
            self.animate(max_steps)
        else:
            while not self.ca.is_finished() and self.ca.time_step < max_steps:
                self.ca.update()
        
        return self.ca.get_statistics()


def load_scenario(filename: str) -> Dict:
    """Carga un escenario desde un archivo JSON"""
    with open(filename, 'r') as f:
        return json.load(f)


def create_classroom_scenario():
    """Crea un escenario de salón de clases"""
    ca = EvacuationCA(13, 28)
    
    # Añadir obstáculos (mesas)
    for i in range(2, 11, 2):
        for j in range(4, 24, 4):
            ca.add_obstacle(i, j, width=2, height=1)
    
    # Añadir salidas
    ca.add_exit([(0, 0)], exit_id=0)
    ca.add_exit([(12, 0)], exit_id=1)
    
    # Añadir peatones
    ca.add_pedestrians_random(30)
    
    # Calcular campos estáticos
    ca.calculate_all_static_fields()
    
    return ca


def create_restaurant_scenario():
    """Crea un escenario de restaurante"""
    ca = EvacuationCA(18, 28)
    
    # Añadir obstáculos (mesas)
    for i in range(2, 16, 4):
        for j in range(4, 24, 6):
            ca.add_obstacle(i, j, width=2, height=2)
    
    # Añadir salidas
    ca.add_exit([(17, 8)], exit_id=0)
    ca.add_exit([(0, 19)], exit_id=1)
    
    # Añadir peatones
    ca.add_pedestrians_random(109)
    
    # Calcular campos estáticos
    ca.calculate_all_static_fields()
    
    return ca


if __name__ == "__main__":
    print("=" * 60)
    print("Simulación de Evacuación con Autómatas Celulares")
    print("=" * 60)
    
    # Crear escenario
    print("\nCreando escenario de salón de clases...")
    ca = create_classroom_scenario()
    
    print(f"Dimensiones: {ca.rows} x {ca.cols}")
    print(f"Peatones: {len(ca.pedestrians)}")
    print(f"Salidas: {len(ca.exits)}")
    print(f"Obstáculos: {len(ca.obstacles)}")
    
    # Visualizar
    print("\nIniciando simulación...")
    visualizer = EvacuationVisualizer(ca)
    stats = visualizer.run_simulation(max_steps=500, visualize=True)
    
    print("\n" + "=" * 60)
    print("Resultados de la Evacuación")
    print("=" * 60)
    print(f"Tiempo total: {stats['time_steps']} pasos ({stats['time_seconds']:.1f} segundos)")
    print(f"Peatones evacuados: {stats['evacuated']}/{stats['total_pedestrians']}")
    print("\nUso de salidas:")
    for exit_id, count in stats['exit_usage'].items():
        print(f"  Salida {exit_id}: {count} personas ({count/stats['total_pedestrians']*100:.1f}%)")
