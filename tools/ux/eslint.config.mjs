// ESLint para el JavaScript del repositorio, en dos dialectos.
//
// Los guiones del sitio: los de backend/static/js/ y los del panel, en backend/static/admin/ (el
// que arranca el editor y el que hace caber las listas). Fija su dialecto: ES2020 en guiones
// clásicos (sin módulos), que el navegador ejecuta tal cual, sin compilar. Una sintaxis posterior
// no pasa, y la de antes de ES2015 tampoco cuando ES2020 tiene la suya: `let` y `const` en vez de
// `var` (y `const` si no se reasigna), funciones flecha en las llamadas de vuelta, plantillas en
// vez de concatenar textos, la forma corta de los objetos, `...` en vez de `arguments`, `apply` u
// `Object.assign`, y `**` en vez de `Math.pow`. Los guiones clásicos de una página comparten el
// ámbito global: ninguno deja nombres sueltos en él, y lo que comparten va en `window.common`
// (common.js).
//
// Las herramientas de tools/ux/, que corre Node: CommonJS, con los globales de Node y también los
// del navegador, porque las funciones que pasan a `page.evaluate` se ejecutan en la página.
//
// A los dos, las recomendadas: variables sin declarar, sin usar o repetidas. Las rutas de `files`
// se leen desde la raíz del repositorio, que es desde donde se corre:
//
//   tools/ux/node_modules/.bin/eslint -c tools/ux/eslint.config.mjs backend/static/js backend/static/admin
//   tools/ux/node_modules/.bin/eslint -c tools/ux/eslint.config.mjs tools/ux
import js from '@eslint/js';
import globals from 'globals';

export default [
  // Lo que escriben las herramientas: capturas, tableros y sus páginas, fuera del repositorio.
  { ignores: ['tools/ux/out/'] },
  js.configs.recommended,
  {
    files: ['backend/**/*.js'],
    languageOptions: {
      ecmaVersion: 2020,
      sourceType: 'script',
      globals: globals.browser,
    },
    rules: {
      'no-var': 'error',
      'prefer-const': 'error',
      'prefer-arrow-callback': 'error',
      'prefer-template': 'error',
      'object-shorthand': 'error',
      'prefer-rest-params': 'error',
      'prefer-spread': 'error',
      'prefer-object-spread': 'error',
      'prefer-exponentiation-operator': 'error',
      'no-implicit-globals': ['error', { lexicalBindings: true }],
    },
  },
  {
    files: ['tools/**/*.js'],
    languageOptions: {
      sourceType: 'commonjs',
      globals: { ...globals.node, ...globals.browser },
    },
  },
];
