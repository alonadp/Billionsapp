// Реестр мини-игр: чтобы добавить новую — создать файл и зарегистрировать здесь + в config.minigames.
import packet from './packet.js';
import port from './port.js';
import pulse from './pulse.js';
import bugs from './bugs.js';
export const GAMES = { packet, port, pulse, bugs };
