<script setup lang="ts">
import { computed, onMounted, reactive, ref, watch } from 'vue'

import { getErrorMessage, http } from '@/api/http'
import ListLifecycleBar from '@/components/ui/ListLifecycleBar.vue'
import StatusBadge from '@/components/ui/StatusBadge.vue'
import { useConfirm } from '@/composables/useConfirm'
import { useLifecycleActions } from '@/composables/useLifecycleActions'
import { useListSelection } from '@/composables/useListSelection'
import { useToast } from '@/composables/useToast'
import { useAuthStore } from '@/stores/auth'

interface AdminUser {
  id: number
  email: string
  full_name: string
  phone?: string | null
  is_active: boolean
  is_staff: boolean
  roles: string[]
  customer_id?: number | null
}

interface Permission {
  id: number
  code: string
  description?: string | null
}

interface RoleRow {
  id: number
  code: string
  name: string
  description?: string | null
  is_system: boolean
  permission_codes: string[]
}

const auth = useAuthStore()
const { confirm } = useConfirm()
const toast = useToast()
const tab = ref<'users' | 'roles'>('users')
const users = ref<AdminUser[]>([])
const roles = ref<RoleRow[]>([])
const permissions = ref<Permission[]>([])
const availableRoleCodes = ref<string[]>([])
const loading = ref(true)
const saving = ref(false)
const error = ref<string | null>(null)
const notice = ref<string | null>(null)
const search = ref('')
const showCreate = ref(false)
const resetFor = ref<AdminUser | null>(null)
const editMatrixRole = ref<RoleRow | null>(null)
const matrixDraft = ref<string[]>([])

const { selected, selectedCount, allSelected, isSelected, toggle, toggleAll, clear } = useListSelection(users)
const {
  visibility,
  busy,
  archiveSelected,
  unarchiveSelected,
  deleteSelected,
} = useLifecycleActions({
  resourceLabel: 'user',
  archivePath: '/users/bulk-archive',
  unarchivePath: '/users/bulk-unarchive',
  deletePath: '/users/bulk-delete',
  onDone: async () => {
    clear()
    await loadUsers()
  },
  errorRef: error,
})

const createForm = reactive({
  full_name: '',
  email: '',
  phone: '',
  password: '',
  role_codes: ['service_advisor'] as string[],
  create_customer_profile: false,
  city: '',
})

const resetForm = reactive({ new_password: '' })

const canManageRoles = computed(() => auth.hasPermission('roles.manage'))

async function loadUsers() {
  const { data } = await http.get<{ items: AdminUser[] }>('/users', {
    params: {
      page: 1,
      page_size: 100,
      search: search.value || undefined,
      visibility: visibility.value,
    },
  })
  users.value = data.items
}

async function loadRoles() {
  if (!canManageRoles.value) return
  const { data } = await http.get<{ roles: RoleRow[]; permissions: Permission[] }>('/roles/matrix')
  roles.value = data.roles
  permissions.value = data.permissions
  availableRoleCodes.value = data.roles.map((r) => r.code)
}

async function load() {
  loading.value = true
  error.value = null
  try {
    await loadUsers()
    await loadRoles()
    if (!availableRoleCodes.value.length) {
      availableRoleCodes.value = ['garage_owner', 'garage_admin', 'service_advisor', 'customer']
    }
  } catch (err) {
    error.value = getErrorMessage(err, 'Failed to load users')
  } finally {
    loading.value = false
  }
}

function toggleCreateRole(code: string) {
  const idx = createForm.role_codes.indexOf(code)
  if (idx >= 0) createForm.role_codes.splice(idx, 1)
  else createForm.role_codes.push(code)
}

async function createUser() {
  if (!createForm.role_codes.length) {
    error.value = 'Pick at least one role'
    return
  }
  saving.value = true
  error.value = null
  notice.value = null
  try {
    await http.post('/users', {
      full_name: createForm.full_name.trim(),
      email: createForm.email.trim(),
      phone: createForm.phone.trim() || null,
      password: createForm.password,
      role_codes: createForm.role_codes,
      create_customer_profile: createForm.create_customer_profile || createForm.role_codes.includes('customer'),
      city: createForm.city || null,
    })
    showCreate.value = false
    createForm.full_name = ''
    createForm.email = ''
    createForm.phone = ''
    createForm.password = ''
    createForm.city = ''
    createForm.role_codes = ['service_advisor']
    createForm.create_customer_profile = false
    notice.value = 'User created'
    toast.success('User created')
    await loadUsers()
  } catch (err) {
    error.value = getErrorMessage(err, 'Failed to create user')
    toast.error(error.value)
  } finally {
    saving.value = false
  }
}

async function toggleActive(user: AdminUser) {
  const nextActive = !user.is_active
  const ok = await confirm({
    title: nextActive ? `Restore ${user.full_name}?` : `Archive ${user.full_name}?`,
    message: nextActive
      ? 'This user will be able to sign in again.'
      : 'Archived users cannot sign in. You can restore them later.',
    confirmLabel: nextActive ? 'Restore user' : 'Archive user',
    tone: nextActive ? 'default' : 'warning',
  })
  if (!ok) return
  error.value = null
  try {
    await http.patch(`/users/${user.id}`, { is_active: nextActive })
    await loadUsers()
    toast.success(nextActive ? `${user.full_name} restored` : `${user.full_name} archived`)
  } catch (err) {
    error.value = getErrorMessage(err, 'Failed to update user')
    toast.error(error.value)
  }
}

async function resetPassword() {
  if (!resetFor.value) return
  saving.value = true
  error.value = null
  notice.value = null
  try {
    await http.post(`/users/${resetFor.value.id}/reset-password`, {
      new_password: resetForm.new_password,
    })
    notice.value = `Password reset for ${resetFor.value.email}`
    toast.success(`Password reset for ${resetFor.value.email}`)
    resetFor.value = null
    resetForm.new_password = ''
  } catch (err) {
    error.value = getErrorMessage(err, 'Failed to reset password')
    toast.error(error.value)
  } finally {
    saving.value = false
  }
}

function openMatrix(role: RoleRow) {
  editMatrixRole.value = role
  matrixDraft.value = [...role.permission_codes]
}

function togglePerm(code: string) {
  const idx = matrixDraft.value.indexOf(code)
  if (idx >= 0) matrixDraft.value.splice(idx, 1)
  else matrixDraft.value.push(code)
}

async function saveMatrix() {
  if (!editMatrixRole.value) return
  saving.value = true
  error.value = null
  notice.value = null
  try {
    await http.put(`/roles/${editMatrixRole.value.id}/permissions`, {
      permission_codes: matrixDraft.value,
    })
    notice.value = `Updated ${editMatrixRole.value.name} permissions`
    toast.success(`Updated ${editMatrixRole.value.name} permissions`)
    editMatrixRole.value = null
    await loadRoles()
  } catch (err) {
    error.value = getErrorMessage(err, 'Failed to update role matrix')
    toast.error(error.value)
  } finally {
    saving.value = false
  }
}

watch(visibility, () => void loadUsers())

onMounted(() => void load())
</script>

<template>
  <div class="space-y-6">
    <section class="flex flex-wrap items-end justify-between gap-3">
      <div>
        <p class="text-xs font-semibold uppercase tracking-[0.16em] text-[#b8962d]">Access control</p>
        <h1 class="font-display mt-1 text-3xl font-semibold text-black sm:text-4xl">Users & roles</h1>
        <p class="mt-2 max-w-xl text-sm text-black/55">
          Add staff or customers, reset passwords, and tune who can do what.
        </p>
      </div>
      <div class="flex gap-2">
        <button
          class="ab-btn !rounded-2xl"
          :class="tab === 'users' ? 'ab-btn-primary' : 'ab-btn-ghost'"
          type="button"
          @click="tab = 'users'"
        >
          Users
        </button>
        <button
          v-if="canManageRoles"
          class="ab-btn !rounded-2xl"
          :class="tab === 'roles' ? 'ab-btn-primary' : 'ab-btn-ghost'"
          type="button"
          @click="tab = 'roles'"
        >
          Role matrix
        </button>
      </div>
    </section>

    <p v-if="error" class="rounded-2xl bg-rose-50 px-4 py-3 text-sm text-rose-700">{{ error }}</p>
    <p v-if="notice" class="rounded-2xl bg-emerald-50 px-4 py-3 text-sm text-emerald-800">{{ notice }}</p>
    <p v-if="loading" class="text-sm text-black/50">Loading…</p>

    <template v-else-if="tab === 'users'">
      <div class="space-y-3">
        <div class="flex flex-wrap gap-2">
          <input
            v-model="search"
            class="ab-input max-w-xs"
            placeholder="Search name, email, phone"
            @keyup.enter="loadUsers"
          />
          <button class="ab-btn ab-btn-ghost !rounded-2xl" type="button" @click="loadUsers">Search</button>
          <button class="ab-btn ab-btn-primary !rounded-2xl" type="button" @click="showCreate = !showCreate">
            {{ showCreate ? 'Close' : 'Add user' }}
          </button>
        </div>
        <ListLifecycleBar
          v-model:visibility="visibility"
          :selected-count="selectedCount"
          :archiving="busy"
          @archive="archiveSelected(selected)"
          @unarchive="unarchiveSelected(selected)"
          @remove="deleteSelected(selected)"
        />
      </div>

      <form
        v-if="showCreate"
        class="grid gap-4 rounded-[1.25rem] border border-[#e8dfc4] bg-white p-5 sm:grid-cols-2"
        @submit.prevent="createUser"
      >
        <div>
          <label class="ab-label">Full name</label>
          <input v-model="createForm.full_name" class="ab-input" required />
        </div>
        <div>
          <label class="ab-label">Email</label>
          <input v-model="createForm.email" class="ab-input" type="email" required />
        </div>
        <div>
          <label class="ab-label">Phone</label>
          <input v-model="createForm.phone" class="ab-input" placeholder="Required for customers" />
        </div>
        <div>
          <label class="ab-label">Temp password</label>
          <input v-model="createForm.password" class="ab-input" type="password" required minlength="8" />
        </div>
        <div class="sm:col-span-2">
          <p class="ab-label">Roles</p>
          <div class="mt-2 flex flex-wrap gap-2">
            <button
              v-for="code in availableRoleCodes"
              :key="code"
              type="button"
              class="rounded-full px-3 py-1.5 text-xs font-semibold"
              :class="
                createForm.role_codes.includes(code)
                  ? 'bg-[#d4af37] text-black'
                  : 'bg-[#f7f3e8] text-black/55'
              "
              @click="toggleCreateRole(code)"
            >
              {{ code.replaceAll('_', ' ') }}
            </button>
          </div>
        </div>
        <label class="flex items-center gap-2 text-sm sm:col-span-2">
          <input v-model="createForm.create_customer_profile" type="checkbox" />
          Also create customer portal profile
        </label>
        <button class="ab-btn ab-btn-primary !rounded-2xl sm:col-span-2" type="submit" :disabled="saving">
          {{ saving ? 'Creating…' : 'Create user' }}
        </button>
      </form>

      <div class="space-y-3 md:hidden">
        <article v-for="user in users" :key="`m-${user.id}`" class="rounded-2xl border border-[#e8dfc4] bg-white p-4">
          <div class="flex items-start gap-3">
            <input class="mt-1" type="checkbox" :checked="isSelected(user.id)" @change="toggle(user.id)" />
            <div class="min-w-0 flex-1">
              <p class="font-semibold">{{ user.full_name }}</p>
              <p class="break-all text-xs text-black/45">{{ user.email }}</p>
              <p v-if="user.phone" class="text-xs text-black/45">{{ user.phone }}</p>
              <div class="mt-2 flex flex-wrap gap-1">
                <span
                  v-for="role in user.roles"
                  :key="role"
                  class="rounded-full bg-[#f7f3e8] px-2 py-0.5 text-[11px] font-semibold text-black/70"
                >
                  {{ role.replaceAll('_', ' ') }}
                </span>
              </div>
              <div class="mt-2">
                <StatusBadge :status="user.is_active ? 'ACTIVE' : 'INACTIVE'" />
              </div>
              <div class="mt-3 flex flex-wrap gap-2">
                <button class="ab-btn ab-btn-ghost !rounded-xl !px-3 !py-1.5 text-xs" type="button" @click="resetFor = user">
                  Reset password
                </button>
                <button class="ab-btn ab-btn-ghost !rounded-xl !px-3 !py-1.5 text-xs" type="button" @click="toggleActive(user)">
                  {{ user.is_active ? 'Deactivate' : 'Activate' }}
                </button>
              </div>
            </div>
          </div>
        </article>
      </div>
      <div class="hidden overflow-x-auto rounded-[1.25rem] border border-[#e8dfc4] bg-white md:block">
        <table class="w-full text-left text-sm">
          <thead class="border-b border-[#efe6cf] bg-[#faf7f0] text-xs uppercase tracking-wide text-black/45">
            <tr>
              <th class="w-10 px-4 py-3">
                <input type="checkbox" :checked="allSelected" @change="toggleAll()" />
              </th>
              <th class="px-4 py-3 font-semibold">Person</th>
              <th class="px-4 py-3 font-semibold">Roles</th>
              <th class="px-4 py-3 font-semibold">Status</th>
              <th class="px-4 py-3 font-semibold" />
            </tr>
          </thead>
          <tbody class="divide-y divide-[#efe6cf]">
            <tr v-for="user in users" :key="user.id">
              <td class="px-4 py-3">
                <input type="checkbox" :checked="isSelected(user.id)" @change="toggle(user.id)" />
              </td>
              <td class="px-4 py-3">
                <p class="font-semibold">{{ user.full_name }}</p>
                <p class="text-xs text-black/45">{{ user.email }}</p>
                <p v-if="user.phone" class="text-xs text-black/45">{{ user.phone }}</p>
              </td>
              <td class="px-4 py-3">
                <div class="flex flex-wrap gap-1">
                  <span
                    v-for="role in user.roles"
                    :key="role"
                    class="rounded-full bg-[#f7f3e8] px-2 py-0.5 text-[11px] font-semibold text-black/70"
                  >
                    {{ role.replaceAll('_', ' ') }}
                  </span>
                </div>
              </td>
              <td class="px-4 py-3">
                <StatusBadge :status="user.is_active ? 'ACTIVE' : 'INACTIVE'" />
              </td>
              <td class="px-4 py-3 text-right">
                <div class="flex flex-wrap justify-end gap-2">
                  <button class="ab-btn ab-btn-ghost !rounded-xl !px-3 !py-1.5 text-xs" type="button" @click="resetFor = user">
                    Reset password
                  </button>
                  <button class="ab-btn ab-btn-ghost !rounded-xl !px-3 !py-1.5 text-xs" type="button" @click="toggleActive(user)">
                    {{ user.is_active ? 'Deactivate' : 'Activate' }}
                  </button>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <form
        v-if="resetFor"
        class="fixed inset-x-4 bottom-4 z-40 mx-auto max-w-md rounded-[1.25rem] border border-[#e8dfc4] bg-white p-5 shadow-xl sm:inset-x-auto"
        @submit.prevent="resetPassword"
      >
        <p class="text-xs font-semibold uppercase tracking-wide text-[#b8962d]">Reset password</p>
        <p class="mt-1 font-semibold">{{ resetFor.full_name }} · {{ resetFor.email }}</p>
        <input
          v-model="resetForm.new_password"
          class="ab-input mt-3"
          type="password"
          required
          minlength="8"
          placeholder="New temporary password"
        />
        <div class="mt-3 flex gap-2">
          <button class="ab-btn ab-btn-primary !rounded-2xl" type="submit" :disabled="saving">Save</button>
          <button class="ab-btn ab-btn-ghost !rounded-2xl" type="button" @click="resetFor = null">Cancel</button>
        </div>
      </form>
    </template>

    <template v-else>
      <div class="space-y-3">
        <article
          v-for="role in roles"
          :key="role.id"
          class="rounded-[1.25rem] border border-[#e8dfc4] bg-white p-5"
        >
          <div class="flex flex-wrap items-start justify-between gap-3">
            <div>
              <h2 class="font-display text-xl font-semibold">{{ role.name }}</h2>
              <p class="text-sm text-black/50">{{ role.description || role.code }}</p>
              <p class="mt-2 text-xs text-black/45">{{ role.permission_codes.length }} permissions</p>
            </div>
            <button class="ab-btn ab-btn-primary !rounded-2xl" type="button" @click="openMatrix(role)">
              Edit matrix
            </button>
          </div>
          <div class="mt-3 flex flex-wrap gap-1">
            <span
              v-for="code in role.permission_codes"
              :key="code"
              class="rounded-full bg-[#f7f3e8] px-2 py-0.5 text-[11px] font-medium text-black/65"
            >
              {{ code }}
            </span>
          </div>
        </article>
      </div>

      <div
        v-if="editMatrixRole"
        class="fixed inset-0 z-40 flex items-end justify-center bg-black/30 p-4 sm:items-center"
      >
        <form
          class="max-h-[85vh] w-full max-w-2xl overflow-auto rounded-[1.25rem] border border-[#e8dfc4] bg-white p-5"
          @submit.prevent="saveMatrix"
        >
          <h3 class="font-display text-2xl font-semibold">{{ editMatrixRole.name }}</h3>
          <p class="mt-1 text-sm text-black/50">Toggle permissions for this role.</p>
          <div class="mt-4 grid gap-2 sm:grid-cols-2">
            <label
              v-for="perm in permissions"
              :key="perm.code"
              class="flex cursor-pointer items-start gap-2 rounded-xl border border-[#efe6cf] px-3 py-2 text-sm"
            >
              <input
                type="checkbox"
                class="mt-1"
                :checked="matrixDraft.includes(perm.code)"
                @change="togglePerm(perm.code)"
              />
              <span>
                <span class="font-semibold">{{ perm.code }}</span>
                <span class="mt-0.5 block text-xs text-black/45">{{ perm.description }}</span>
              </span>
            </label>
          </div>
          <div class="mt-4 flex gap-2">
            <button class="ab-btn ab-btn-primary !rounded-2xl" type="submit" :disabled="saving">
              {{ saving ? 'Saving…' : 'Save matrix' }}
            </button>
            <button class="ab-btn ab-btn-ghost !rounded-2xl" type="button" @click="editMatrixRole = null">
              Cancel
            </button>
          </div>
        </form>
      </div>
    </template>
  </div>
</template>
