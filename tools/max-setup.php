<?php
/* Настройка дубля заявок в MAX. Запуск только из Shell-клиента хостинга:
     php ~/www/csm-ci.ru/tools/max-setup.php            — найти получателей и сохранить
     php ~/www/csm-ci.ru/tools/max-setup.php test       — отправить проверочное сообщение
   Перед запуском в ~/csm-data/max.json должен лежать ключ бота: {"token":"..."}
   Получатели — все, кто нажал «Начать» в диалоге с ботом, и групповые чаты, куда бот добавлен. */
if (PHP_SAPI !== 'cli') { http_response_code(403); exit; }
$file = dirname(__DIR__, 3) . '/csm-data/max.json';
$cfg = json_decode((string)@file_get_contents($file), true);
if (!is_array($cfg) || empty($cfg['token'])) { fwrite(STDERR, "Нет ключа бота в $file\n"); exit(1); }
$api = function (string $method, string $path, ?array $body = null) use ($cfg) {
  $ch = curl_init('https://platform-api.max.ru' . $path);
  curl_setopt_array($ch, [CURLOPT_CUSTOMREQUEST => $method, CURLOPT_RETURNTRANSFER => true, CURLOPT_TIMEOUT => 15,
    CURLOPT_HTTPHEADER => ['Authorization: ' . $cfg['token'], 'Content-Type: application/json']]);
  if ($body !== null) curl_setopt($ch, CURLOPT_POSTFIELDS, json_encode($body, JSON_UNESCAPED_UNICODE));
  $r = curl_exec($ch); $code = curl_getinfo($ch, CURLINFO_RESPONSE_CODE); curl_close($ch);
  return [$code, json_decode((string)$r, true), $r];
};
[$c, $me] = $api('GET', '/me');
if ($c !== 200) { echo "Ключ не принят (HTTP $c)\n"; exit(1); }
echo 'Бот: ' . ($me['name'] ?? '') . ' @' . ($me['username'] ?? '') . "\n";
if (($argv[1] ?? '') === 'test') {
  foreach ((array)($cfg['chat_ids'] ?? []) as $id) echo "chat $id: " . $api('POST', '/messages?chat_id=' . $id, ['text' => 'Проверка: заявки с сайта csm-ci.ru будут приходить сюда.'])[0] . "\n";
  foreach ((array)($cfg['user_ids'] ?? []) as $id) echo "user $id: " . $api('POST', '/messages?user_id=' . $id, ['text' => 'Проверка: заявки с сайта csm-ci.ru будут приходить сюда.'])[0] . "\n";
  exit;
}
$users = []; $chats = [];
[$c, $u] = $api('GET', '/updates?limit=100&timeout=0');
foreach ((array)($u['updates'] ?? []) as $up) {
  if (($up['update_type'] ?? '') === 'bot_started' && !empty($up['user']['user_id'])) $users[$up['user']['user_id']] = $up['user']['name'] ?? '';
  if (($up['update_type'] ?? '') === 'message_created' && !empty($up['message']['sender']['user_id']) && ($up['message']['recipient']['chat_type'] ?? '') === 'dialog')
    $users[$up['message']['sender']['user_id']] = $up['message']['sender']['name'] ?? '';
}
[$c, $ch] = $api('GET', '/chats?count=50');
foreach ((array)($ch['chats'] ?? []) as $x) if (($x['type'] ?? '') === 'chat') $chats[$x['chat_id']] = $x['title'] ?? '';
foreach ($users as $id => $n) echo "Пользователь: $n ($id)\n";
foreach ($chats as $id => $n) echo "Групповой чат: $n ($id)\n";
if (!$users && !$chats) { echo "Получателей нет: напишите боту «Начать» или добавьте его в чат администраторов и запустите ещё раз.\n"; exit(1); }
$cfg['user_ids'] = array_values(array_unique(array_merge((array)($cfg['user_ids'] ?? []), array_keys($users))));
$cfg['chat_ids'] = array_values(array_unique(array_merge((array)($cfg['chat_ids'] ?? []), array_keys($chats))));
file_put_contents($file, json_encode($cfg, JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT));
chmod($file, 0600);
echo "Сохранено. Проверка: php " . __FILE__ . " test\n";
