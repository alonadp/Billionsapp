// Бот SteelRock: на любое личное сообщение отвечает кнопкой «Играть».
import { api } from 'sdk';
import { APP_URL } from '../lib/app.js';

export default async function (message) {
  if (message.chat.type !== 'private') return;
  await api.sendMessage({
    chat_id: message.chat.id,
    text: 'SteelRock: обставь комнату, запусти ферму и копи монеты.',
    reply_markup: { inline_keyboard: [[{ text: 'Играть', web_app: { url: APP_URL } }]] },
  });
  await api.setChatMenuButton({ chat_id: message.chat.id, menu_button: { type: 'web_app', text: 'Играть', web_app: { url: APP_URL } } });
}
