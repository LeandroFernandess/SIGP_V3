import { Spinner } from "../components/Spinner";

/** Espera pela sessão. */
export function LoadingScreen() {
  return (
    <div className="flex min-h-dvh items-center justify-center text-primary">
      <Spinner size={24} />
    </div>
  );
}
