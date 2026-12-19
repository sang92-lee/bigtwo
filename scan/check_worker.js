// 서버 코드(worker.js) 문법 검사. 읽기만 하고 실행하지 않는다. 맥에 node가 없어 맥 기본 jsc로 돈다.
// 쓰는 법: jsc scan/check_worker.js -- <검사할 파일>     결과: 'OK' 또는 'SYNTAX <오류>' 한 줄
var p = arguments[0];
try { checkModuleSyntax(readFile(p)); print('OK'); }
catch (e) { print('SYNTAX ' + String(e).slice(0, 200)); }
