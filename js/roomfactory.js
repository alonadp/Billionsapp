// Комната игры: рисованные слои из art/rooms (см. isoroom.js).
import { IsoRoom } from './isoroom.js';
export const createRoom = (canvas, state, hooks) => IsoRoom.create(canvas, state, hooks);
