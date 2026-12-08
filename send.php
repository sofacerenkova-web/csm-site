<?php
/* Приём заявок с сайта ЦСМ: письмо администратору + журнал согласий на обработку ПДн. */
declare(strict_types=1);
header('Content-Type: application/json; charset=utf-8');
header('X-Robots-Tag: noindex');

const MAIL_TO   = 'zcm0711@mail.ru';
const MAIL_FROM = 'noreply@csm-ci.ru';

function out(int $code, array $data): void { http_response_code($code); echo json_encode($data, JSON_UNESCAPED_UNICODE); exit; }

/* папка данных вне корня сайта: журнал согласий, ключ защиты, счётчики */
$home = dirname(__DIR__, 2);
$dataDir = (is_dir($home) && is_writable($home)) ? $home . '/csm-data' : __DIR__ . '/.data';
if (!is_dir($dataDir)) @mkdir($dataDir, 0700, true);
if (str_ends_with($dataDir, '/.data') && !file_exists($dataDir . '/.htaccess')) @file_put_contents($dataDir . '/.htaccess', "Require all denied\n");
$keyFile = $dataDir . '/form.key';
if (!is_file($keyFile)) @file_put_contents($keyFile, bin2hex(random_bytes(32)), LOCK_EX);
$KEY = (string)@file_get_contents($keyFile);
if (strlen($KEY) < 32) $KEY = hash('sha256', __FILE__ . php_uname());
$now = time();
$ip  = $_SERVER['REMOTE_ADDR'] ?? '';
$ua  = $_SERVER['HTTP_USER_AGENT'] ?? '';

/* запросы не с нашего сайта и без браузера */
$origin = $_SERVER['HTTP_ORIGIN'] ?? '';
$host = strtolower(preg_replace('~^www\.~i', '', (string)($_SERVER['HTTP_HOST'] ?? '')));
if ($origin !== '' && strtolower(preg_replace('~^https?://(www\.)?~i', '', $origin)) !== $host) out(403, ['ok' => false]);
if ($ua === '' || preg_match('~curl|wget|python|httpclient|okhttp|go-http|java/|libwww|scrapy|headless~i', $ua)) out(403, ['ok' => false]);

/* выдача одноразовой метки формы: браузер запрашивает её перед отправкой */
if ($_SERVER['REQUEST_METHOD'] === 'GET' && isset($_GET['token'])) {
  header('Cache-Control: no-store');
  out(200, ['t' => $now, 's' => hash_hmac('sha256', (string)$now, $KEY)]);
}
if ($_SERVER['REQUEST_METHOD'] !== 'POST') out(405, ['ok' => false]);

$raw = file_get_contents('php://input', false, null, 0, 20000);
$in = json_decode($raw ?: '', true);
if (!is_array($in)) $in = $_POST;

$clean = static function ($v, int $max): string {
  $v = is_string($v) ? $v : '';
  $v = preg_replace('/[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]/u', '', $v) ?? '';
  return mb_substr(trim($v), 0, $max);
};

/* ловушка: скрытое поле заполняют только боты — делаем вид, что всё хорошо */
if (!empty($in['website'])) out(200, ['ok' => true]);

/* метка формы: подпись сервера, не старше 2 часов */
$tt = (int)($in['_t'] ?? 0); $ts = (string)($in['_s'] ?? '');
if ($tt <= 0 || $now - $tt > 7200 || !hash_equals(hash_hmac('sha256', (string)$tt, $KEY), $ts)) out(403, ['ok' => false, 'error' => 'token']);
/* человек не заполняет форму быстрее 1,5 секунды */
if ((int)($in['_f'] ?? 0) < 1500) out(200, ['ok' => true]);

$name    = $clean($in['name'] ?? '', 100);
$phone   = $clean($in['phone'] ?? '', 40);
$dir     = $clean($in['direction'] ?? '', 100);
$comment = $clean($in['comment'] ?? '', 1000);
$form    = $clean($in['form'] ?? '', 30);
$page    = $clean($in['page'] ?? '', 300);
$doctor  = $clean($in['doctor'] ?? '', 120);
$cver    = $clean($in['consent_version'] ?? '', 20);
$consent = !empty($in['consent']) && $in['consent'] !== 'false';
$ads     = !empty($in['ads']) && $in['ads'] !== 'false';

$digits = preg_replace('/\D/', '', $phone) ?? '';
/* 8XXXXXXXXXX и 7XXXXXXXXXX → +7 (XXX) XXX-XX-XX для письма */
$d10 = strlen($digits) === 11 && ($digits[0] === '8' || $digits[0] === '7') ? substr($digits, 1) : (strlen($digits) === 10 ? $digits : '');
$phoneOut = $d10 !== '' ? sprintf('+7 (%s) %s-%s-%s', substr($d10, 0, 3), substr($d10, 3, 3), substr($d10, 6, 2), substr($d10, 8, 2)) : $phone;
if ($name === '' || mb_strlen($name) > 60 || strlen($digits) < 10 || strlen($digits) > 15 || !preg_match('~^[\d\s()+\-.]+$~', $phone) || !$consent) out(422, ['ok' => false, 'error' => 'validation']);
/* ссылки в заявке — признак спама */
if (preg_match('~https?:|www\.|\[url|<a\s|\.(com|net|org|xyz|top|info|biz|online|site|shop)\b~iu', $name . ' ' . $comment)) out(422, ['ok' => false, 'error' => 'links']);

/* ограничения частоты: 5 заявок за 10 минут с одного IP, 3 за сутки на один номер, 60 в час всего */
$limit = static function (string $file, int $window, int $max) use ($now): bool {
  $hits = array_filter(array_map('intval', @file($file, FILE_IGNORE_NEW_LINES) ?: []), fn($t) => $t > $now - $window);
  if (count($hits) >= $max) return false;
  $hits[] = $now; @file_put_contents($file, implode("\n", $hits), LOCK_EX); return true;
};
if (!$limit($dataDir . '/rl_' . md5($ip), 600, 5)) out(429, ['ok' => false, 'error' => 'rate']);
if (!$limit($dataDir . '/rp_' . md5($KEY . $digits), 86400, 3)) out(429, ['ok' => false, 'error' => 'rate']);
if (!$limit($dataDir . '/rl_all', 3600, 60)) out(429, ['ok' => false, 'error' => 'rate']);

/* источник заявки: UTM-метки и yclid, сохранённые на сайте при входе по рекламе */
$utmIn = is_array($in['utm'] ?? null) ? $in['utm'] : [];
$utm = [];
foreach (['utm_source', 'utm_medium', 'utm_campaign', 'utm_content', 'utm_term', 'yclid', 'gclid', 'group', 'source_type', 'source', 'landing', 'referrer'] as $k) {
  $v = $clean(is_scalar($utmIn[$k] ?? null) ? (string)$utmIn[$k] : '', 200);
  if ($v !== '') $utm[$k] = $v;
}
$src = 'прямой заход или поиск';
if (!empty($utm['yclid']) || (isset($utm['utm_source']) && preg_match('~yandex|direct~i', $utm['utm_source']) && preg_match('~cpc|ppc|cpm|paid|context~i', $utm['utm_medium'] ?? 'cpc'))) $src = 'Яндекс Директ';
elseif (!empty($utm['gclid'])) $src = 'Google Реклама';
elseif (!empty($utm['utm_source'])) $src = $utm['utm_source'] . (!empty($utm['utm_medium']) ? ' / ' . $utm['utm_medium'] : '');
elseif (!empty($utm['referrer'])) $src = 'переход с ' . $utm['referrer'];
$utmText = "\nИсточник: $src\n";
$lbl = ['group' => 'Группа объявлений', 'source_type' => 'Тип площадки', 'source' => 'Площадка'];
foreach (['utm_source', 'utm_medium', 'utm_campaign', 'utm_content', 'utm_term', 'group', 'source_type', 'source', 'yclid', 'gclid'] as $k) if (isset($utm[$k])) $utmText .= ($lbl[$k] ?? $k) . ": {$utm[$k]}\n";
if (isset($utm['landing'])) $utmText .= "Страница входа: {$utm['landing']}\n";

$forms = ['zapis' => 'Форма записи на странице', 'modal' => 'Окно «Записаться»'];
$when = (new DateTime('now', new DateTimeZone('Asia/Krasnoyarsk')))->format('d.m.Y H:i');

$body = "Новая заявка с сайта csm-ci.ru\n\n"
      . "Имя: $name\nТелефон: $phoneOut" . ($phoneOut !== $phone ? " (введено: $phone)" : '') . "\n"
      . ($dir !== '' ? "Направление: $dir\n" : '')
      . ($doctor !== '' ? "Врач: $doctor\n" : '')
      . ($comment !== '' ? "Комментарий: $comment\n" : '')
      . "\nСогласие на обработку ПДн: да (версия текста $cver)\n"
      . 'Согласие на рекламные рассылки: ' . ($ads ? 'да' : 'нет') . "\n"
      . 'Форма: ' . ($forms[$form] ?? $form) . "\nСтраница: $page\nВремя (Красноярск): $when\n"
      . $utmText;

$subject = '=?UTF-8?B?' . base64_encode('Заявка с сайта: ' . $name . ($dir !== '' ? ' — ' . $dir : '')) . '?=';
$headers = implode("\r\n", [
  'From: =?UTF-8?B?' . base64_encode('Сайт ЦСМ') . '?= <' . MAIL_FROM . '>',
  'MIME-Version: 1.0',
  'Content-Type: text/plain; charset=UTF-8',
  'Content-Transfer-Encoding: base64',
]);
$sent = @mail(MAIL_TO, $subject, chunk_split(base64_encode($body)), $headers, '-f' . MAIL_FROM);

/* дубль заявки в MAX: ключ бота и получатели в ~/csm-data/max.json (вне сайта, в репозиторий не попадает) */
$maxSent = null;
$maxCfg = @json_decode((string)@file_get_contents($dataDir . '/max.json'), true);
if (is_array($maxCfg) && !empty($maxCfg['token']) && function_exists('curl_init')) {
  $maxSent = false;
  $targets = [];
  foreach ((array)($maxCfg['chat_ids'] ?? []) as $id) $targets[] = 'chat_id=' . rawurlencode((string)$id);
  foreach ((array)($maxCfg['user_ids'] ?? []) as $id) $targets[] = 'user_id=' . rawurlencode((string)$id);
  foreach ($targets as $q) {
    $ch = curl_init('https://platform-api.max.ru/messages?' . $q);
    curl_setopt_array($ch, [CURLOPT_POST => true, CURLOPT_RETURNTRANSFER => true, CURLOPT_CONNECTTIMEOUT => 4, CURLOPT_TIMEOUT => 6,
      CURLOPT_HTTPHEADER => ['Authorization: ' . $maxCfg['token'], 'Content-Type: application/json'],
      CURLOPT_POSTFIELDS => json_encode(['text' => mb_substr($body, 0, 3900)], JSON_UNESCAPED_UNICODE)]);
    curl_exec($ch);
    if ((int)curl_getinfo($ch, CURLINFO_RESPONSE_CODE) === 200) $maxSent = true;
    curl_close($ch);
  }
}

/* журнал согласий: дата, IP, версия текста согласия, форма, результат отправки */
$log = [date('c'), $ip, 'consent=' . $cver, 'ads=' . ($ads ? 1 : 0), 'form=' . $form, 'page=' . $page, 'mail=' . ($sent ? 'ok' : 'fail'), 'max=' . ($maxSent === null ? 'off' : ($maxSent ? 'ok' : 'fail'))];
@file_put_contents($dataDir . '/consent-log.tsv', implode("\t", $log) . "\n", FILE_APPEND | LOCK_EX);

if (!$sent && !$maxSent) out(500, ['ok' => false, 'error' => 'mail']);
out(200, ['ok' => true]);
