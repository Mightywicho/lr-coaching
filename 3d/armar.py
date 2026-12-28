"""Junta en esta carpeta los modelos 3D de nombres.json. Uso: python3 armar.py RUTA_DEL_CLON (ver LEEME.txt)."""
import gzip, json, pathlib, struct, sys

AQUI = pathlib.Path(__file__).resolve().parent
ORIGEN = pathlib.Path(sys.argv[1]) / 'data'

MUSCULOS = {
    'Abductors': 'Abductores', 'Adductors': 'Aductores', 'Biceps': 'Bíceps', 'Calves': 'Pantorrillas', 'Chest': 'Pecho',
    'Core': 'Abdomen', 'Forearms': 'Antebrazo', 'Front Delts': 'Hombro frontal', 'Glutes': 'Glúteos',
    'Hamstrings': 'Femorales', 'Hip Flexors': 'Flexores de cadera', 'Lats': 'Dorsales', 'Lower Back': 'Espalda baja',
    'Obliques': 'Oblicuos', 'Quads': 'Cuádriceps', 'Rear Delts': 'Hombro posterior', 'Side Delts': 'Hombro lateral',
    'Tibialis': 'Tibial', 'Traps': 'Trapecio', 'Triceps': 'Tríceps', 'Upper Back': 'Espalda alta',
}
ERRORES = {
    'Arms do not straighten': 'No estira los brazos',
    'Arms go too far back': 'Lleva los brazos muy atrás',
    'Arms go too high': 'Sube de más los brazos',
    'Arms go too low': 'Baja de más los brazos',
    'Arms stop short': 'No termina de estirar',
    'Back knee stays too high': 'La rodilla de atrás no baja',
    'Back leaves the pad': 'Despega la espalda',
    'Back rounds': 'Redondea la espalda',
    'Back stays flat': 'No enrolla la espalda',
    'Bar stops too high': 'No baja la barra completa',
    'Body jerks up': 'Da tirones con el cuerpo',
    'Body leans away': 'Se ladea',
    'Body leans forward to help': 'Se inclina para ayudarse',
    'Body rocks forward': 'Se va hacia adelante',
    'Body swings': 'Se balancea',
    'Body swings to help': 'Se balancea para ayudarse',
    'Chest caves in': 'Hunde el pecho',
    'Chest falls forward': 'El pecho cae hacia adelante',
    'Chest stays far from the bar': 'El pecho no llega a la barra',
    'Chin reaches for the bar': 'Estira el cuello para llegar',
    'Chin stays below the bar': 'La barbilla no pasa la barra',
    'Elbows bend into a press': 'Dobla los codos como en un press',
    'Elbows bend into a row': 'Dobla los codos como en un remo',
    'Elbows bend too much': 'Dobla mucho los codos',
    'Elbows bend, it becomes a pushdown': 'Dobla los codos y trabaja el tríceps',
    'Elbows drift forward': 'Codos hacia adelante',
    'Elbows drop': 'Deja caer los codos',
    'Elbows flare out': 'Codos muy abiertos',
    'Elbows go too high': 'Sube de más los codos',
    'Elbows spread apart': 'Separa los codos',
    'Elbows stop too early': 'Los codos no llegan atrás',
    'Feet stay too far out': 'No acerca los pies',
    'Going up too far': 'Sube de más',
    'Handles stop too high': 'No baja el agarre completo',
    'Hands stop too high': 'No baja las manos completas',
    'Head drops forward': 'Deja caer la cabeza',
    'Head is thrown back': 'Echa la cabeza atrás',
    'Heels rise only half of the way': 'Sube los talones a la mitad',
    'Hips are too high': 'Cadera muy alta',
    'Hips come off the bench': 'Despega la cadera del banco',
    'Hips drop': 'Deja caer la cadera',
    'Hips lift to help': 'Levanta la cadera para ayudarse',
    'Hips roll back': 'Gira la cadera hacia atrás',
    'Hips roll open': 'Abre la cadera',
    'Hips sag': 'Hunde la cadera',
    'Hips sit back to pull': 'Se sienta para jalar',
    'Hips start too low': 'Empieza con la cadera muy baja',
    'Hips stop too low': 'No sube la cadera completa',
    'Knees cave in': 'Rodillas hacia adentro',
    'Knees do not straighten': 'No estira las rodillas',
    'Leaning back at the top': 'Se echa atrás al final',
    'Leaning back to help': 'Se echa atrás para ayudarse',
    'Leaning back to pull': 'Se echa atrás para jalar',
    'Leaning far back': 'Se echa muy atrás',
    'Leaning on the weight': 'Se echa encima del peso',
    'Leaning over to push off': 'Se inclina para impulsarse',
    'Leg stops halfway': 'Se queda a la mitad',
    'Legs close only halfway': 'Cierra solo la mitad',
    'Legs kick to help': 'Patea para ayudarse',
    'Legs lift only a little': 'Sube poco las piernas',
    'Legs open only halfway': 'Abre solo la mitad',
    'Lower back arches': 'Arquea la espalda baja',
    'Not deep enough': 'Le falta profundidad',
    'Only half of the way': 'Hace solo la mitad',
    'Only half of the way down': 'Baja solo la mitad',
    'Only the arms move': 'Mueve solo los brazos',
    'Pulling on the neck': 'Jala el cuello',
    'Ribs lift and the back arches': 'Levanta las costillas y arquea',
    'Rushing the reps': 'Va muy rápido',
    'Shoulders creep up to the ears': 'Encoge los hombros',
    'Squat is too shallow': 'Le falta profundidad',
    'Squatting instead of hinging': 'Hace sentadilla en vez de bisagra',
    'Torso tips over the front leg': 'El torso cae sobre la pierna',
    'Upper back slouches': 'Encorva la espalda alta',
    'Weight drifts forward': 'El peso se va adelante',
    'Wrists bend back': 'Dobla las muñecas',
}


def guarda(origen, destino):
    destino.parent.mkdir(exist_ok=True)
    datos = origen.read_bytes()
    # mtime=0: el mismo modelo da siempre el mismo archivo y git no lo ve como cambio
    destino.write_bytes(gzip.compress(datos, 9, mtime=0) if origen.suffix == '.bin' else datos)


ids = sorted(set(json.loads((AQUI / 'nombres.json').read_text()).values()))
catalogo = {e['id']: e for e in json.loads((ORIGEN / 'catalog.json').read_text())}
salida, rigs, equipos = {}, set(), set()
for i in ids:
    e = catalogo[i]
    salida[i] = {
        'm': [[MUSCULOS[m['name']], m['share']] for m in e['muscles']],
        'e': [[m['id'], m['region'], ERRORES[m['label']]] for m in e['mistakes']],
    }
    for sexo in ('male', 'female'):
        archivo = ORIGEN / 'clips' / f'{i}-{sexo}.bin'
        datos = archivo.read_bytes()
        cab = json.loads(datos[8:struct.unpack('<I', datos[4:8])[0]])
        rigs.add(cab['rig'])
        equipos |= {cab[k] for k in ('prop', 'stationary') if cab.get(k)}
        equipos |= {p[0] for p in cab.get('pieces') or []} | set(cab.get('rigid') or [])
        guarda(archivo, AQUI / 'clips' / archivo.name)
for origen, destino, nombres in (('rigs', 'esqueletos', rigs), ('equipment', 'equipos', equipos)):
    for n in sorted(nombres):
        for ext in ('.json', '.bin'):
            guarda(ORIGEN / origen / (n + ext), AQUI / destino / (n + ext))
(AQUI / 'catalogo.json').write_text(json.dumps(salida, ensure_ascii=False, separators=(',', ':')))
print(len(ids), 'modelos,', len(equipos), 'aparatos,', len(rigs), 'esqueletos')
