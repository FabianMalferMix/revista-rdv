// Formateador de ESLint para el CI: cada problema en una línea, con su archivo, su línea, su
// columna y su regla, y además una anotación de GitHub Actions, que GitHub enseña junto al código.
// Lo usan las dos pasadas de ESLint del job `navegador` (`-f ./tools/ux/eslint-github.js`); en
// local, ESLint escribe con su formato de siempre. ESLint ya no trae un formato de una línea por
// problema, y setup-node no registra uno que lea su salida.
const path = require('path');
const { annotation } = require('./common');

module.exports = function format(results, context) {
  const cwd = (context && context.cwd) || process.cwd();
  const lines = [];
  const counts = { error: 0, warning: 0 };
  for (const result of results) {
    const file = path.relative(cwd, result.filePath).split(path.sep).join('/');
    for (const message of result.messages) {
      const level = message.severity === 2 ? 'error' : 'warning';
      // Un error de sintaxis no tiene regla.
      const rule = message.ruleId;
      const [line, col] = [message.line || 1, message.column || 1];
      counts[level] += 1;
      lines.push(`${file}:${line}:${col}  ${level}  ${message.message}${rule ? `  ${rule}` : ''}`);
      lines.push(
        annotation(
          `${message.message}${rule ? ` (regla ${rule})` : ''}\nEn local lo repite ` +
            'python3 tools/ci/checks.py --only eslint; tools/ux/README.md explica las dos ' +
            'configuraciones.',
          level,
          { file, line, col, title: rule ? `ESLint ${rule}` : 'ESLint' }
        )
      );
    }
  }
  if (counts.error + counts.warning) {
    const count = (n, one, many) => `${n} ${n === 1 ? one : many}`;
    lines.push(
      '',
      `${count(counts.error, 'error', 'errores')} y ${count(counts.warning, 'aviso', 'avisos')} de ESLint.`
    );
  }
  return lines.join('\n');
};
