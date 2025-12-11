import os
import json
import asyncio
import chainlit as cl
from typing import List, Optional, Tuple, Any

async def open_map():
    key = os.getenv("GOOGLE_MAPS_API_KEY", "CLAVE_NO_ENCONTRADA")
    print(f"DEBUG: Google Maps Key loaded: {key[:5]}...")    
    """Opens the custom Map element in the sidebar."""
    map_props = {"latitude": 6.2442, "longitude": -75.5812, "zoom": 12, "apiKey": os.getenv("GOOGLE_MAPS_API_KEY", "")} 
    custom_element = cl.CustomElement(name="Map", props=map_props, display="inline")
    await cl.ElementSidebar.set_title("🗺️ Travel Map")
    await cl.ElementSidebar.set_elements([custom_element], key="map-canvas")

async def draw_route_on_map(
    coordinates: List[List[float]],
    travel_mode: str = "DRIVING"
):
    """Sends coordinates to the Map Custom Element to draw a route."""
    if not coordinates:
        return
    fn = cl.CopilotFunction(
        name="draw-route",
        args={"coordinates": coordinates, "travelMode": travel_mode.upper()}
    )
    await fn.acall()

async def set_single_marker(
    coordinate: List[float],
    zoom: int = 15
):
    """Sends a single marker coordinate to the Map Custom Element."""
    if not coordinate or len(coordinate) != 2:
        return
    fn = cl.CopilotFunction(
        name="set-marker",
        args={"latitude": coordinate[0], "longitude": coordinate[1], "zoom": zoom}
    )
    await fn.acall()

def parse_coords_string(coord_str: str) -> Optional[List[float]]:
    """Convierte una cadena "lat,lon" a una lista [lat, lon]."""
    try:
        lat_str, lon_str = coord_str.split(',')
        return [float(lat_str.strip()), float(lon_str.strip())]
    except (ValueError, AttributeError):
        return None


def extract_route_coordinates(
    tool_output_json: str
) -> Tuple[Optional[List[List[float]]], Optional[str]]:
    """
    Parses the JSON output from travel tools (get_travel_time_tool, etc.) 
    and attempts to extract coordinates and travel mode.
    
    Returns: A tuple (coordinates, travel_mode) or (None, None).
    """
    try:
        data = json.loads(tool_output_json)
        coordinates: List[List[float]] = []
        travel_mode: str = "DRIVING" # Default mode
        
        if not isinstance(data, dict):
             return None, None
        
        # --- NUEVA LÓGICA PARA RUTA (Origin/Destination) ---
        # El ejemplo de salida que proporcionaste es de este formato
        origin_str = data.get('origin_coords')
        destination_str = data.get('destination_coords')
        
        origin_coords = parse_coords_string(origin_str) if origin_str else None
        destination_coords = parse_coords_string(destination_str) if destination_str else None
        
        if origin_coords and destination_coords:
            # Si tenemos origen y destino, los añadimos para dibujar la ruta (línea recta)
            coordinates.append(origin_coords)
            coordinates.append(destination_coords)
        elif origin_coords:
            # Si solo hay origen, se trata como un punto único
            coordinates.append(origin_coords)
        # ----------------------------------------------------

        # 1. Intentar extraer coordenadas para una RUTA COMPLETA (Polilínea)
        # Esto es para manejar salidas de herramientas que ya incluyen la polilínea.
        if 'coordinates' in data and isinstance(data['coordinates'], list):
            # Priorizamos la polilínea si está disponible
            coordinates = data['coordinates']
        
        # 2. Caso de punto único (ej. de geocoding)
        elif 'coords' in data and isinstance(data['coords'], list) and len(data['coords']) == 2:
            # Esto sobrescribe o añade un punto único si se detecta
            if not coordinates: # Solo si no hemos encontrado ya origen/destino/polilínea
                 coordinates.append(data['coords']) 

        # Intentar obtener el modo de viaje (si está disponible en la salida)
        if 'mode' in data and isinstance(data['mode'], str):
            travel_mode = data['mode'].upper()
        elif 'travel_mode' in data and isinstance(data['travel_mode'], str):
            travel_mode = data['travel_mode'].upper()

        # Si se encuentra una lista de coordenadas válida
        if coordinates:
            # Si solo es un punto, el modo no importa tanto, usamos el por defecto.
            return coordinates, travel_mode
        
        return None, None
        
    except (json.JSONDecodeError, AttributeError, TypeError) as e:
        # Esto ocurre si tool_output_json no es un JSON válido o la estructura no coincide.
        print(f"Error parsing route JSON in map_handler: {e}")
        return None, None
        

async def render_map_from_json(route_json_output: str):
    """
    Main function to be called from app.py.
    It parses the route JSON and executes the necessary Chainlit UI calls.
    """
    coordinates, travel_mode = extract_route_coordinates(route_json_output)
    
    if coordinates:
        await open_map() # 1. Open the sidebar map
        await asyncio.sleep(0.1) # Small pause to ensure map initializes

        if len(coordinates) == 1:
            await set_single_marker(coordinates[0])
        else:
            # 2. Draw the route or marker
            await draw_route_on_map(coordinates, travel_mode=travel_mode)
        
        return True # Success
    
    return False # No coordinates found