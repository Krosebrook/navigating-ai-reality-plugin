declare module 'claude-code' {
  interface PluginState {
    'reality-lens-mods': {
      streak: number
      todayMs: number
      claims: Array<{ label: 'SOURCED' | 'GENERATED'; text: string; url?: string; host?: string }>
    }
  }
}

