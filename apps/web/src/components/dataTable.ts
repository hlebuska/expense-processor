export interface DataTableColumn {
  key: string
  type: 'text' | 'number' | 'date'
  hideable?: boolean
  label: string
  width?: string
}

export type DataTableRow = Record<string, string | number | null | undefined>
