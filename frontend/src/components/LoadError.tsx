import { Button } from "./Button";

/** Propriedades do {@link LoadError}. */
export interface LoadErrorProps {
  message: string;
  onRetry: () => void;
}

/** Uma consulta falhou: a mensagem, anunciada, e o botão para tentar de novo. */
export function LoadError({ message, onRetry }: LoadErrorProps) {
  return (
    <div className="flex flex-col items-start gap-3">
      <p role="alert">{message}</p>
      <Button variant="secondary" onClick={onRetry}>
        Tentar de novo
      </Button>
    </div>
  );
}
