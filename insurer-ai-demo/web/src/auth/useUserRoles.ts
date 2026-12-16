import { useEffect, useState } from "react";

import { rolesFromToken } from "./jwt";

/** Roles shown in the header so the effect of permission-aware retrieval is visible. */
export function useUserRoles(getToken: () => Promise<string>): string[] {
  const [roles, setRoles] = useState<string[]>([]);

  useEffect(() => {
    let cancelled = false;
    getToken()
      .then((token) => {
        if (!cancelled) setRoles(rolesFromToken(token));
      })
      .catch(() => undefined);
    return () => {
      cancelled = true;
    };
  }, [getToken]);

  return roles;
}
