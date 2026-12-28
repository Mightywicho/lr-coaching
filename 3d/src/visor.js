/* Visor 3D del ejercicio. La app lo importa solo cuando alguien toca «Ver en 3D»: ni three.js ni los modelos se
   piden al abrir el entreno. `datos` es la carpeta de los modelos y `descarga.aviso` va diciendo cuánto ha bajado. */
import { ExercisePlayer } from './player.js'
import { descarga } from './asset.js'

export { descarga }

export function abrirVisor(canvas, datos, alTocarMusculo) {
  return new ExercisePlayer(canvas, { data: datos, accent: 0x0066ff, onMuscle: alTocarMusculo })
}
