// node oracle_cli.js reach "<fenA>" "<fenB>"  -> prints true/false (is fenB one legal move after fenA, en passant field ignored)
// node oracle_cli.js moves "<fen>"            -> prints the legal moves in UCI, one JSON array
const fs = require('fs'), path = require('path');
eval(fs.readFileSync(path.join(__dirname, 'oracle.js'), 'utf8') + ';globalThis.O={reachable,legal,parseFen,uci,statusOf,make,toFen};');
const [cmd, a, b] = process.argv.slice(2);
if (cmd === 'reach') console.log(String(O.reachable(a, b)));
else if (cmd === 'moves') console.log(JSON.stringify(O.legal(O.parseFen(a)).map(O.uci).sort()));
else if (cmd === 'after') { const p = O.parseFen(a); const m = O.legal(p).find(x => O.uci(x) === b); console.log(m ? O.toFen(O.make(p, m)) : 'ILLEGAL'); }
else if (cmd === 'status') console.log(O.statusOf(O.parseFen(a)));

