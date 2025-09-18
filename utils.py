import json
import os
import argparse
from collections import defaultdict
def arg_parser():
    parser = argparse.ArgumentParser(description='Psychoacoustic Metrics Computation')
    parser.add_argument('-f', '--path_general', type=str, required=True, 
                        help='Path to Psychoacoustic wav folder')
    return parser.parse_args()


def mkdir_folder_wav_name(output_path, wav_name, png_string, folder_string):
    output_path_folder = os.path.join(output_path, f'{folder_string}')
    print(f"The output path for the signal plot is: {output_path_folder}")
    if not os.path.exists(output_path_folder):
        os.makedirs(output_path_folder)
        print(f"The output signal folder was created: {output_path_folder}")
    
    
    #adding the output_path_folder}") + wav_name + '_signal.png' to save the signal plot in the correct folder
    wav_name_path = os.path.join(output_path_folder, wav_name + f'{png_string}')
    print(f"The output path for the signal plot is: {wav_name_path}")

    
    return output_path_folder, wav_name_path

def combine_jsons_loudness(mission_number, folder_path):
    """
    Devuelve: { "<audio.wav>": { ...solo claves 'loudness_*'... }, ... }
    """
    result = defaultdict(dict)
    for file_audio, metrics in _scan_jsons(mission_number, folder_path, "LOUDNESS"):
        _merge_dict_inplace(result[file_audio], _filter_metrics(metrics, "loudness_"))
    return dict(result)

def combine_jsons_roughness(mission_number, folder_path):
    result = defaultdict(dict)
    for file_audio, metrics in _scan_jsons(mission_number, folder_path, "ROUGHNESS"):
        _merge_dict_inplace(result[file_audio], _filter_metrics(metrics, "roughness_"))
    return dict(result)

def combine_jsons_sharpness(mission_number, folder_path):
    result = defaultdict(dict)
    for file_audio, metrics in _scan_jsons(mission_number, folder_path, "SHARPNESS"):
        _merge_dict_inplace(result[file_audio], _filter_metrics(metrics, "sharpness_"))
    return dict(result)

def combine_jsons(mission_number, folder_path):
    roughness_by_file = combine_jsons_roughness(mission_number, folder_path)
    loudness_by_file  = combine_jsons_loudness(mission_number, folder_path)
    sharpness_by_file = combine_jsons_sharpness(mission_number, folder_path)

    final_by_file = defaultdict(dict)

    for file_audio, m in roughness_by_file.items():
        _merge_dict_inplace(final_by_file[file_audio], m)
    for file_audio, m in loudness_by_file.items():
        _merge_dict_inplace(final_by_file[file_audio], m)
    for file_audio, m in sharpness_by_file.items():
        _merge_dict_inplace(final_by_file[file_audio], m)

    final_combined = {
        "ROUGHNESS": roughness_by_file,
        "LOUDNESS":  loudness_by_file,
        "SHARPNESS": sharpness_by_file,
        "BY_FILE":   dict(final_by_file)   # métricas juntas por audio
    }

    # Salidas
    json_roughness = os.path.join(folder_path, "ROUGHNESS_combined.json")
    json_loudness  = os.path.join(folder_path, "LOUDNESS_combined.json")
    json_sharpness = os.path.join(folder_path, "SHARPNESS_combined.json")
    json_combined  = os.path.join(folder_path, "ROUGHNESS_LOUDNESS_SHARPNESS_combined.json")

    with open(json_roughness, "w", encoding="utf-8") as f:
        json.dump(to_jsonable(roughness_by_file), f, indent=4, ensure_ascii=False)
    with open(json_loudness, "w", encoding="utf-8") as f:
        json.dump(to_jsonable(loudness_by_file), f, indent=4, ensure_ascii=False)
    with open(json_sharpness, "w", encoding="utf-8") as f:
        json.dump(to_jsonable(sharpness_by_file), f, indent=4, ensure_ascii=False)
    with open(json_combined, "w", encoding="utf-8") as f:
        json.dump(to_jsonable(final_combined), f, indent=4, ensure_ascii=False)



def to_jsonable(x):
    import numpy as np
    if isinstance(x, (np.floating, np.integer)):
        return x.item()
    if isinstance(x, np.bool_):
        return bool(x)
    if isinstance(x, np.ndarray):
        return x.tolist()
    if isinstance(x, (list, tuple)):
        return [to_jsonable(i) for i in x]
    if isinstance(x, dict):
        return {k: to_jsonable(v) for k, v in x.items()}
    return x



def _ensure_dict(x):
    return x if isinstance(x, dict) else {}

def _filter_metrics(metrics: dict, prefix: str) -> dict:
    m = _ensure_dict(metrics)
    return {k: v for k, v in m.items() if isinstance(k, str) and k.startswith(prefix)}

def _merge_dict_inplace(dst: dict, src: dict):
    """Fusión superficial (claves de primer nivel)."""
    for k, v in _ensure_dict(src).items():
        dst[k] = v

def _scan_jsons(mission_number, folder_path, name_contains: str):
    """
    Devuelve lista de (file_audio, metrics_filtradas) para todos los JSON cuyo nombre contiene name_contains.
    """
    out = []
    for i in range(1, mission_number + 1):
        mission_folder = os.path.join(folder_path, f"Mision_{i}")
        if not os.path.isdir(mission_folder):
            continue
        for fname in os.listdir(mission_folder):
            if not (fname.endswith(".json") and name_contains in fname):
                continue
            fpath = os.path.join(mission_folder, fname)
            with open(fpath, "r", encoding="utf-8") as f:
                data = json.load(f)

            file_audio = data.get("file") or os.path.splitext(fname)[0]
            metrics = _ensure_dict(data.get("metrics"))
            out.append((file_audio, metrics))
    return out

