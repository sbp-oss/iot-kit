<?php
header("Content-Type: application/json");
header("Cache-Control: no-store");
if ($_SERVER["REQUEST_METHOD"] !== "GET") { http_response_code(405); exit; }
$ctx=stream_context_create(["http"=>["timeout"=>3]]);
$result=@file_get_contents("http://127.0.0.1:8089/api/history",false,$ctx);
if ($result===false) { http_response_code(503); echo json_encode(["error"=>"Start hub on port 8089"]); } else { echo $result; }
