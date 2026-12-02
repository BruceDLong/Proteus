<?php
declare(strict_types=1);

use OAuth2\GrantType\AuthorizationCode;
use OAuth2\GrantType\RefreshToken;
use OAuth2\Request;
use OAuth2\Response;
use OAuth2\Server;
use OAuth2\Storage\Pdo as OAuthStorage;

const ISSUER = 'https://infomage.com/clip';
const RESOURCE = ISSUER . '/mcp';
const CLIENT = 'https://chatgpt.com/oauth/client.json';
const CALLBACK = 'https://chatgpt.com/connector_platform_oauth_redirect';
const SCOPE = 'clip:use';
const RESOURCE_METADATA = 'https://infomage.com/.well-known/oauth-protected-resource/clip/mcp';

umask(0077);
date_default_timezone_set('UTC');
require __DIR__ . '/vendor/autoload.php';

function metadata(string $kind): array {
    if ($kind === 'resource') {
        return ['resource' => RESOURCE, 'resource_name' => 'Proteus CLIP',
            'authorization_servers' => [ISSUER], 'scopes_supported' => [SCOPE],
            'bearer_methods_supported' => ['header']];
    }
    return ['issuer' => ISSUER, 'authorization_endpoint' => ISSUER . '/authorize',
        'token_endpoint' => ISSUER . '/token', 'response_types_supported' => ['code'],
        'grant_types_supported' => ['authorization_code', 'refresh_token'],
        'token_endpoint_auth_methods_supported' => ['none'], 'code_challenge_methods_supported' => ['S256'],
        'scopes_supported' => [SCOPE, 'offline_access'], 'client_id_metadata_document_supported' => true,
        'authorization_response_iss_parameter_supported' => true];
}

function fail(int $status, string $error): never {
    http_response_code($status);
    header('Content-Type: application/json');
    echo json_encode(['error' => $error]);
    exit;
}

function database(): PDO {
    $db = new PDO('sqlite:' . __DIR__ . '/grants.sqlite', null, null, [PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION]);
    $db->exec('PRAGMA busy_timeout=5000');
    return $db;
}

// Accept a fixed HTTPS client document. Never fetch a URL supplied by a caller.
function verifyChatGPTClient(): void {
    $cache = __DIR__ . '/client-verified';
    if (is_file($cache) && filemtime($cache) > time() - 3600) return;
    $curl = curl_init(CLIENT);
    curl_setopt_array($curl, [CURLOPT_RETURNTRANSFER => true, CURLOPT_TIMEOUT => 6,
        CURLOPT_PROTOCOLS => CURLPROTO_HTTPS, CURLOPT_FAILONERROR => true]);
    $text = curl_exec($curl);
    $doc = $text === false ? null : json_decode($text, true);
    if (($doc['client_id'] ?? null) !== CLIENT || !in_array(CALLBACK, $doc['redirect_uris'] ?? [], true) ||
        !in_array('none', $doc['token_endpoint_auth_methods_supported'] ?? [$doc['token_endpoint_auth_method'] ?? ''], true)) {
        fail(503, 'ChatGPT client metadata could not be verified');
    }
    touch($cache);
}

function makeServer(OAuthStorage $storage): Server {
    $options = ['enforce_pkce' => true, 'enforce_state' => true, 'always_issue_new_refresh_token' => true,
        'refresh_token_lifetime' => 90 * 86400, 'auth_code_lifetime' => 120];
    $server = new Server($storage, $options, [new AuthorizationCode($storage), new RefreshToken($storage, $options)]);
    // This library's PKCE-capable controller preserves the challenge on the code.
    $server->setAuthorizeController(new OAuth2\OpenID\Controller\AuthorizeController(
        $storage, ['code' => new OAuth2\ResponseType\AuthorizationCode($storage, $options)],
        $options, $server->getScopeUtil()
    ));
    return $server;
}

function sendAuthResponse(Response $response): never {
    if ($location = $response->getHttpHeader('Location')) {
        $response->setHttpHeader('Location', $location . (str_contains($location, '?') ? '&' : '?') . 'iss=' . rawurlencode(ISSUER));
    }
    $response->send();
    exit;
}

function authorize(Server $server): void {
    $method = $_SERVER['REQUEST_METHOD'];
    if (!in_array($method, ['GET', 'POST'], true)) fail(405, 'GET or POST required');
    ini_set('session.use_strict_mode', '1');
    session_name('PROTEUS_CLIP_CONSENT');
    session_save_path(__DIR__ . '/sessions');
    session_set_cookie_params(['path' => '/clip/authorize', 'secure' => true, 'httponly' => true, 'samesite' => 'Lax']);
    session_start();
    if ($method === 'GET') {
        foreach ($_GET as $value) {
            if (!is_string($value) || strlen($value) > 2048) fail(400, 'invalid_request');
        }
        $p = $_GET;
        if (($p['resource'] ?? '') !== RESOURCE) fail(400, 'invalid_target');
        if (($p['client_id'] ?? '') !== CLIENT || ($p['redirect_uri'] ?? '') !== CALLBACK) fail(400, 'invalid_client');
        if (($p['response_type'] ?? '') !== 'code' || ($p['code_challenge_method'] ?? '') !== 'S256' ||
            !preg_match('/^[A-Za-z0-9_-]{43}$/D', $p['code_challenge'] ?? '')) fail(400, 'invalid_request');
        $p['scope'] ??= SCOPE;
        if (!in_array(SCOPE, explode(' ', $p['scope']), true)) fail(400, 'invalid_scope');
        $response = new Response();
        if (!$server->validateAuthorizeRequest(new Request($p), $response)) sendAuthResponse($response);
        verifyChatGPTClient();
        session_regenerate_id(true);
        $_SESSION = ['params' => $p, 'csrf' => bin2hex(random_bytes(24)), 'expires' => time() + 600];
        // Preserve the Origin on the form POST without disclosing the OAuth query string.
        header('Referrer-Policy: strict-origin');
        header("Content-Security-Policy: default-src 'none'; form-action 'self' " . CALLBACK . "; base-uri 'none'; frame-ancestors 'none'");
        header('Content-Type: text/html; charset=UTF-8');
        $csrf = $_SESSION['csrf'];
        echo '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Connect Proteus CLIP</title><h1>Connect Proteus CLIP to ChatGPT</h1>
<p>Allow ChatGPT to save private model snapshots on your workstation, evaluate Proteus queries, render PNG files, read diagnostics and engine information, and list installed public models.</p>
<form method="post" action="/clip/authorize"><input type="hidden" name="csrf" value="' . $csrf . '">
<label>CLIP connection password <input type="password" name="password" autocomplete="current-password" required></label>
<button type="submit">Allow this connection</button></form></html>';
        return;
    }
    if (($_SESSION['expires'] ?? 0) < time() || !is_string($_POST['csrf'] ?? null) ||
        !hash_equals($_SESSION['csrf'], $_POST['csrf'])) fail(403, 'Consent expired. Reconnect in ChatGPT.');
    $digest = trim(file_get_contents(__DIR__ . '/owner.sha256'));
    if (!is_string($_POST['password'] ?? null) || !hash_equals($digest, hash('sha256', $_POST['password']))) {
        fail(403, 'Incorrect CLIP connection password');
    }
    $params = $_SESSION['params'];
    $_SESSION = [];
    session_destroy();
    sendAuthResponse($server->handleAuthorizeRequest(new Request($params), new Response(), true, 'owner'));
}

function exchange(PDO $db, Server $server): void {
    if ($_SERVER['REQUEST_METHOD'] !== 'POST') fail(405, 'POST required');
    if (($_POST['resource'] ?? '') !== RESOURCE) fail(400, 'invalid_target');
    if (($_POST['client_id'] ?? '') !== CLIENT) fail(400, 'invalid_client');
    foreach ($_POST as $value) {
        if (!is_string($value) || strlen($value) > 2048) fail(400, 'invalid_request');
    }
    // Serialize redemption and rotation so a credential can be spent only once.
    $db->exec('BEGIN IMMEDIATE');
    $response = $server->handleTokenRequest(Request::createFromGlobals());
    foreach (['oauth_authorization_codes', 'oauth_access_tokens', 'oauth_refresh_tokens'] as $table) {
        $db->exec("DELETE FROM $table WHERE expires < CURRENT_TIMESTAMP");
    }
    $db->exec('COMMIT');
    $response->send();
}

function proxyMcp(OAuthStorage $storage): void {
    $header = $_SERVER['HTTP_AUTHORIZATION'] ?? '';
    $token = preg_match('/^Bearer ([A-Za-z0-9._~-]+)$/iD', $header, $m) ? $storage->getAccessToken($m[1]) : null;
    // This database issues tokens for exactly one resource, verified at authorization and exchange.
    if (!$token || $token['expires'] <= time() || $token['client_id'] !== CLIENT || $token['user_id'] !== 'owner' ||
        !in_array(SCOPE, explode(' ', (string)$token['scope']), true)) {
        header('WWW-Authenticate: Bearer resource_metadata="' . RESOURCE_METADATA . '", scope="' . SCOPE . '"');
        fail(401, 'CLIP authorization required');
    }
    $method = $_SERVER['REQUEST_METHOD'];
    if (!in_array($method, ['POST', 'GET', 'DELETE'], true)) fail(405, 'Unsupported MCP method');
    $curl = curl_init('http://127.0.0.1:7682/mcp');
    $headers = ['Accept: application/json, text/event-stream', 'Content-Type: application/json'];
    if (isset($_SERVER['HTTP_MCP_PROTOCOL_VERSION'])) $headers[] = 'MCP-Protocol-Version: ' . $_SERVER['HTTP_MCP_PROTOCOL_VERSION'];
    if ($method === 'POST') {
        $body = file_get_contents('php://input', false, null, 0, 1048577);
        if (strlen($body) > 1048576) fail(413, 'MCP request is too large');
        curl_setopt($curl, CURLOPT_POSTFIELDS, $body);
    }
    curl_setopt_array($curl, [CURLOPT_UNIX_SOCKET_PATH => __DIR__ . '/backend.sock',
        CURLOPT_PROXY => '', CURLOPT_RETURNTRANSFER => true, CURLOPT_CUSTOMREQUEST => $method,
        CURLOPT_HTTPHEADER => $headers, CURLOPT_CONNECTTIMEOUT => 3, CURLOPT_TIMEOUT => 100]);
    $reply = curl_exec($curl);
    if ($reply === false) fail(503, 'The CLIP workstation is unavailable');
    http_response_code(curl_getinfo($curl, CURLINFO_RESPONSE_CODE));
    header('Content-Type: ' . (curl_getinfo($curl, CURLINFO_CONTENT_TYPE) ?: 'application/json'));
    echo $reply;
}

if (PHP_SAPI === 'cli') {
    if (realpath($_SERVER['SCRIPT_FILENAME']) !== __FILE__) return;
    if (in_array($argv[1] ?? '', ['issuer', 'resource'], true)) {
        echo json_encode(metadata($argv[1]), JSON_UNESCAPED_SLASHES) . "\n";
    } elseif (($argv[1] ?? '') === 'init') {
        $db = database();
        $storage = new OAuthStorage($db);
        if (!$db->query("SELECT 1 FROM sqlite_master WHERE name='oauth_clients'")->fetchColumn()) {
            $db->beginTransaction();
            $db->exec($storage->getBuildSql());
            $storage->setClientDetails(CLIENT, null, CALLBACK, 'authorization_code refresh_token', SCOPE . ' offline_access');
            $db->commit();
        }
        if (!is_dir(__DIR__ . '/sessions')) mkdir(__DIR__ . '/sessions', 0700);
    } else { exit(2); }
    exit;
}

header('Cache-Control: no-store');
header('X-Content-Type-Options: nosniff');
header('Referrer-Policy: no-referrer');
header('X-Frame-Options: DENY');
if (($_SERVER['HTTPS'] ?? '') !== 'on' || strtolower($_SERVER['HTTP_HOST'] ?? '') !== 'infomage.com') fail(403, 'Use the HTTPS endpoint');
$path = parse_url($_SERVER['REQUEST_URI'], PHP_URL_PATH);
$origin = $_SERVER['HTTP_ORIGIN'] ?? null;
// Privacy settings can serialize the Origin as "null" on a same-origin form submission.
// Fetch Metadata, the session-bound CSRF token, and the owner password must still match.
$privateFormPost = $origin === 'null' && $path === '/clip/authorize' && $_SERVER['REQUEST_METHOD'] === 'POST'
    && ($_SERVER['HTTP_SEC_FETCH_SITE'] ?? '') === 'same-origin';
if ($origin !== null && $origin !== 'https://infomage.com' && !$privateFormPost) fail(403, 'Origin is not permitted');
try {
    $db = database();
    $storage = new OAuthStorage($db);
    switch ($path) {
        case '/clip/mcp': proxyMcp($storage); break;
        case '/clip/authorize': authorize(makeServer($storage)); break;
        case '/clip/token': exchange($db, makeServer($storage)); break;
        default: fail(404, 'Unknown endpoint');
    }
} catch (Throwable $e) {
    error_log('Proteus CLIP gateway: ' . get_class($e));
    fail(503, 'CLIP gateway temporarily unavailable');
}
