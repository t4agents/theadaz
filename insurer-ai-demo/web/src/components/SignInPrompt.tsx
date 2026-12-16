export function SignInPrompt({ onSignIn }: { onSignIn: () => void }) {
  return (
    <main className="signin">
      <h1>Insurer AI Assistant</h1>
      <p>Sign in with your organisation account to continue.</p>
      <button onClick={onSignIn}>Sign in with Microsoft</button>
    </main>
  );
}
