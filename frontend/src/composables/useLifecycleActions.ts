import { ref } from 'vue'

import { getErrorMessage, http } from '@/api/http'
import { useConfirm } from '@/composables/useConfirm'
import { useToast } from '@/composables/useToast'

type Visibility = 'active' | 'archived' | 'all'

type BulkResult = {
  succeeded: number[]
  failed: { id: number; ok: boolean; detail?: string | null }[]
}

export function useLifecycleActions(opts: {
  resourceLabel: string
  archivePath: string
  unarchivePath: string
  deletePath: string
  onDone: () => Promise<void> | void
  errorRef?: { value: string | null }
}) {
  const { confirm } = useConfirm()
  const toast = useToast()
  const busy = ref(false)
  const visibility = ref<Visibility>('active')

  async function runBulk(path: string, ids: number[], kind: 'archive' | 'unarchive' | 'delete') {
    if (!ids.length) return
    const noun = ids.length === 1 ? opts.resourceLabel : `${opts.resourceLabel}s`
    const titles = {
      archive: `Archive ${ids.length} ${noun}?`,
      unarchive: `Restore ${ids.length} ${noun}?`,
      delete: `Delete ${ids.length} ${noun}?`,
    }
    const messages = {
      archive: 'Archived records are hidden from the default list. You can restore them later.',
      unarchive: 'These records will show again in the active list.',
      delete: 'This permanently removes the selected records. Related jobs or stock may block deletion.',
    }
    const ok = await confirm({
      title: titles[kind],
      message: messages[kind],
      detail: `IDs: ${ids.slice(0, 12).join(', ')}${ids.length > 12 ? '…' : ''}`,
      confirmLabel: kind === 'delete' ? 'Delete permanently' : kind === 'archive' ? 'Archive' : 'Restore',
      tone: kind === 'delete' ? 'danger' : kind === 'archive' ? 'warning' : 'default',
    })
    if (!ok) return

    busy.value = true
    if (opts.errorRef) opts.errorRef.value = null
    try {
      const { data } = await http.post<BulkResult>(path, { ids })
      const okCount = data.succeeded?.length ?? 0
      const failCount = data.failed?.length ?? 0
      if (failCount && opts.errorRef) {
        opts.errorRef.value = data.failed
          .slice(0, 3)
          .map((f) => `#${f.id}: ${f.detail || 'failed'}`)
          .join(' · ')
      }
      if (failCount && !okCount) {
        toast.error(`Could not ${kind} the selected ${noun}`, 'Action failed')
      } else if (failCount) {
        toast.warning(`${okCount} succeeded, ${failCount} failed`, 'Partial success')
      } else {
        const done =
          kind === 'archive' ? 'Archived' : kind === 'unarchive' ? 'Restored' : 'Deleted'
        toast.success(`${done} ${okCount} ${noun}`)
      }
      await opts.onDone()
    } catch (err) {
      const msg = getErrorMessage(err, `Failed to ${kind}`)
      if (opts.errorRef) opts.errorRef.value = msg
      toast.error(msg)
    } finally {
      busy.value = false
    }
  }

  return {
    visibility,
    busy,
    archiveSelected: (ids: number[]) => runBulk(opts.archivePath, ids, 'archive'),
    unarchiveSelected: (ids: number[]) => runBulk(opts.unarchivePath, ids, 'unarchive'),
    deleteSelected: (ids: number[]) => runBulk(opts.deletePath, ids, 'delete'),
  }
}
