interface Props {
  name: string;
  roles: string[];
  onSignOut: () => void;
}

export function Header({ name, roles, onSignOut }: Props) {
  return (
    <header className="header">
      <div>
        <h1>Insurer AI Assistant</h1>
        <p className="subtitle">Answers are grounded in documents you are allowed to read.</p>
      </div>
      <div className="user">
        <span className="user-name">{name}</span>
        <span className="roles">
          {roles.length === 0 ? (
            <span className="chip">public access</span>
          ) : (
            roles.map((role) => (
              <span key={role} className="chip role">
                {role}
              </span>
            ))
          )}
        </span>
        <button className="secondary" onClick={onSignOut}>
          Sign out
        </button>
      </div>
    </header>
  );
}
