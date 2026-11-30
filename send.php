<?php
/* Приём заявок с сайта ЦСМ: письмо администратору + журнал согласий на обработку ПДн. */
declare(strict_types=1);
header('Content-Type: application/json; charset=utf-8');
header('X-Robots-Tag: noindex');

const MAIL_TO   = 'zcm0711@mail.ru';
const MAIL_FROM = 'noreply@csm-ci.ru';

function out(int $code, array $data): void { http_response_code($code); echo json_encode($data, JSON_UNESCAPED_UNICODE); exit; }
if ($_SERVER['REQUEST_METHOD'] !== 'POST') out(405, ['ok' => false]);

$raw = file_get_contents('php://input', false, null, 0, 20000);
$in = json_decode($raw ?: '', true);
if (!is_array($in)) $in = $_POST;

$clean = static function ($v, int $max): string {
  $v = is_string($v) ? $v : '';
  $v = preg_replace('/[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]/u', '', $v) ?? '';
  return mb_substr(trim($v), 0, $max);
};

if (!empty($in['website'])) out(200, ['ok' => true]);            // ловушка для ботов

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
if ($name === '' || strlen($digits) < 10 || !$consent) out(422, ['ok' => false, 'error' => 'validation']);

/* простая защита от частых отправок с одного IP */
$ip = $_SERVER['REMOTE_ADDR'] ?? '';
$home = dirname(__DIR__, 2);
$dataDir = (is_dir($home) && is_writable($home)) ? $home . '/csm-data' : __DIR__ . '/.data';
if (!is_dir($dataDir)) @mkdir($dataDir, 0700, true);
if (str_ends_with($dataDir, '/.data') && !file_exists($dataDir . '/.htaccess')) @file_put_contents($dataDir . '/.htaccess', "Require all denied\n");
$rl = $dataDir . '/rl_' . md5($ip);
$now = time();
$hits = array_filter(array_map('intval', @file($rl, FILE_IGNORE_NEW_LINES) ?: []), fn($t) => $t > $now - 600);
if (count($hits) >= 5) out(429, ['ok' => false, 'error' => 'rate']);
$hits[] = $now; @file_put_contents($rl, implode("\n", $hits));

$forms = ['zapis' => 'Форма записи на странице', 'modal' => 'Окно «Записаться»'];
$when = (new DateTime('now', new DateTimeZone('Asia/Krasnoyarsk')))->format('d.m.Y H:i');

$body = "Новая заявка с сайта csm-ci.ru\n\n"
      . "Имя: $name\nТелефон: $phone\n"
      . ($dir !== '' ? "Направление: $dir\n" : '')
      . ($doctor !== '' ? "Врач: $doctor\n" : '')
      . ($comment !== '' ? "Комментарий: $comment\n" : '')
      . "\nСогласие на обработку ПДн: да (версия текста $cver)\n"
      . 'Согласие на рекламные рассылки: ' . ($ads ? 'да' : 'нет') . "\n"
      . 'Форма: ' . ($forms[$form] ?? $form) . "\nСтраница: $page\nВремя (Красноярск): $when\n";

$subject = '=?UTF-8?B?' . base64_encode('Заявка с сайта: ' . $name . ($dir !== '' ? ' — ' . $dir : '')) . '?=';
$headers = implode("\r\n", [
  'From: =?UTF-8?B?' . base64_encode('Сайт ЦСМ') . '?= <' . MAIL_FROM . '>',
  'MIME-Version: 1.0',
  'Content-Type: text/plain; charset=UTF-8',
  'Content-Transfer-Encoding: base64',
]);
$sent = @mail(MAIL_TO, $subject, chunk_split(base64_encode($body)), $headers, '-f' . MAIL_FROM);

/* журнал согласий: дата, IP, версия текста согласия, форма, результат отправки */
$log = [date('c'), $ip, 'consent=' . $cver, 'ads=' . ($ads ? 1 : 0), 'form=' . $form, 'page=' . $page, 'mail=' . ($sent ? 'ok' : 'fail')];
@file_put_contents($dataDir . '/consent-log.tsv', implode("\t", $log) . "\n", FILE_APPEND | LOCK_EX);

if (!$sent) out(500, ['ok' => false, 'error' => 'mail']);
out(200, ['ok' => true]);
