import { createLucideIcon } from "lucide-react";

/**
 * "G" do Google, que o Lucide não tem. Segue a grade e o traço dos demais e herda
 * a cor do texto: o logotipo colorido fugiria dos tokens (PRD §12.2).
 */
export const Google = createLucideIcon("google", [
  ["path", { d: "M18 6a8.5 8.5 0 1 0 2.5 6H12", key: "g" }],
]);
