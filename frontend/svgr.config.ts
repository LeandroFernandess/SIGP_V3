import svgr from "vite-plugin-svgr";

/**
 * SVG como componente React, otimizado com SVGO no build (PRD §12.4). Usado
 * pelo Vite e pelo Vitest, para os dois verem o mesmo resultado.
 */
export const svgrPlugin = () =>
  svgr({
    svgrOptions: {
      plugins: ["@svgr/plugin-svgo", "@svgr/plugin-jsx"],
      svgoConfig: {
        // O viewBox é o que permite redimensionar o desenho.
        plugins: [{ name: "preset-default", params: { overrides: { removeViewBox: false } } }],
      },
    },
  });
