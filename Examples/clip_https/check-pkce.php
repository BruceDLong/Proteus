<?php
// Run after "composer install". All test grants live only in this process.
if (PHP_SAPI !== 'cli') exit(1);
require __DIR__ . '/gateway.php';

function expect(bool $ok, string $message): void {
    if (!$ok) throw new RuntimeException($message);
}
$db = new PDO('sqlite::memory:');
$storage = new OAuth2\Storage\Pdo($db);
$db->exec($storage->getBuildSql());
$storage->setClientDetails(CLIENT, null, CALLBACK, 'authorization_code refresh_token', SCOPE);
$server = makeServer($storage);
$verifier = bin2hex(random_bytes(32));
$params = ['client_id' => CLIENT, 'redirect_uri' => CALLBACK, 'response_type' => 'code',
    'state' => bin2hex(random_bytes(16)), 'scope' => SCOPE, 'code_challenge_method' => 'S256',
    'code_challenge' => rtrim(strtr(base64_encode(hash('sha256', $verifier, true)), '+/', '-_'), '=')];
$response = $server->handleAuthorizeRequest(new OAuth2\Request($params), new OAuth2\Response(), true, 'owner');
parse_str(parse_url($response->getHttpHeader('Location'), PHP_URL_QUERY), $callback);
expect(isset($callback['code']), 'Expected an authorization code');
$grant = ['client_id' => CLIENT, 'redirect_uri' => CALLBACK, 'grant_type' => 'authorization_code', 'code' => $callback['code']];
$request = fn($fields) => new OAuth2\Request([], $fields, [], [], [], ['REQUEST_METHOD' => 'POST']);
$wrong = $server->handleTokenRequest($request($grant + ['code_verifier' => bin2hex(random_bytes(32))]));
expect($wrong->getStatusCode() === 400 && !$wrong->getParameter('access_token'), 'Verifier mismatch must reject the exchange');
$correct = $request($grant + ['code_verifier' => $verifier]);
expect((bool)$server->handleTokenRequest($correct)->getParameter('access_token'), 'Expected a successful exchange');
expect($server->handleTokenRequest($correct)->getStatusCode() === 400, 'A code must be redeemed only once');
echo "CLIP OAuth PKCE checks passed.\n";
