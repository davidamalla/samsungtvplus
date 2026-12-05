#!/usr/bin/env python3
"""
Samsung TV Plus M3U and EPG Generator (Solo España)
Genera los archivos estáticos .m3u y .xml de España para TiviMate
"""

import os
import sys
import json
import gzip
import requests
from io import BytesIO

# Configuración con las URLs reales de datos
APP_URL = 'https://i.mjh.nz/SamsungTVPlus/.channels.json.gz'
EPG_URL = 'https://i.mjh.nz/SamsungTVPlus/{region}.xml.gz'
PLAYBACK_URL = 'https://jmp2.uk/{slug}'
TIMEOUT = (10, 30)  # connect, read timeouts
OUTPUT_DIR = 'output'
PLAYLIST_FILE = 'samsung_tvplus_es.m3u'
EPG_FILE = 'samsung_tvplus_es.xml'

# Ajustes fijos para España
REGION = 'es'
INCLUDE_DRM = True  # Cambia a False si quieres excluir canales con DRM
START_CHNO = 1
SORT_BY = 'chno'    # 'chno' (por número de canal) o 'name' (alfabético)

def download_and_decompress(url):
    """Descarga y descomprime el contenido gzip desde la URL"""
    print(f"Descargando {url}...")
    response = requests.get(url, timeout=TIMEOUT)
    response.raise_for_status()
    
    with gzip.GzipFile(fileobj=BytesIO(response.content)) as gz:
        return gz.read()

def get_channel_data():
    """Descarga y procesa los datos de canales de Samsung TV Plus"""
    json_data = download_and_decompress(APP_URL)
    return json.loads(json_data)

def get_epg_data(region):
    """Descarga la guía EPG de la región especificada"""
    url = EPG_URL.format(region=region)
    return download_and_decompress(url)

def generate_m3u_playlist(data, channels):
    """Genera el contenido de la lista M3U"""
    lines = ['#EXTM3U']
    
    if SORT_BY == 'name':
        sorted_channels = sorted(channels.items(), key=lambda x: x[1]['name'].strip().lower())
    else:
        sorted_channels = sorted(channels.items(), key=lambda x: x[1].get('chno', 999999))
    
    current_chno = START_CHNO
    
    for channel_id, channel in sorted_channels:
        if channel.get('license_url') and not INCLUDE_DRM:
            continue
        
        name = channel['name']
        logo = channel.get('logo', '')
        group = channel.get('group', 'General')
        
        # Limpia barras iniciales del slug por seguridad
        slug = data['slug'].format(id=channel_id).lstrip('/')
        url = PLAYBACK_URL.format(slug=slug)
        
        if channel.get('license_url'):
            name = f"{name} [DRM]"
        
        if channel.get('chno') and START_CHNO == 1:
            chno = channel['chno']
        else:
            chno = current_chno
            current_chno += 1
        
        extinf_line = f'#EXTINF:-1 tvg-id="{channel_id}" tvg-name="{name}" tvg-logo="{logo}" group-title="{group}" tvg-chno="{chno}"'
        
        if channel.get('license_url'):
            extinf_line += f' drm="true" license-url="{channel["license_url"]}"'
        
        extinf_line += f',{name}'
        lines.extend([extinf_line, url])
    
    return '\n'.join(lines)

def save_files(playlist_content, epg_content):
    """Guarda los archivos M3U y XML en la carpeta output"""
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    playlist_path = os.path.join(OUTPUT_DIR, PLAYLIST_FILE)
    with open(playlist_path, 'w', encoding='utf-8') as f:
        f.write(playlist_content)
    print(f"Lista M3U guardada en: {playlist_path}")
    
    epg_path = os.path.join(OUTPUT_DIR, EPG_FILE)
    with open(epg_path, 'wb') as f:
        f.write(epg_content)
    print(f"Guía XML guardada en: {epg_path}")

def main():
    print("Generador Samsung TV Plus (España)")
    print("=" * 40)
    
    try:
        data = get_channel_data()
        
        if REGION not in data.get('regions', {}):
            print(f"Error: No se encontró la región '{REGION}'.")
            sys.exit(1)
            
        channels = data['regions'][REGION].get('channels', {})
        print(f"Canales encontrados en España: {len(channels)}")
        
        playlist_content = generate_m3u_playlist(data, channels)
        epg_content = get_epg_data(REGION)
        
        save_files(playlist_content, epg_content)
        print("\n¡Proceso completado con éxito!")
        
    except Exception as e:
        print(f"Error durante la ejecución: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()
