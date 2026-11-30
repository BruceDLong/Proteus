<?php
// sshd leaves Unix socket files behind after an interrupted remote forward.
if (PHP_SAPI !== 'cli') exit(1);
$path = __DIR__ . '/backend.sock';
if (!file_exists($path)) exit(0);
if (filetype($path) !== 'socket') exit(1);
$live = @stream_socket_client('unix://' . $path, $errno, $error, 2);
if ($live || $errno !== 111) exit(1);
exit(unlink($path) ? 0 : 1);
