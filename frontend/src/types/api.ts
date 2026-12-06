export interface TokenResponse {
  access_token: string
  refresh_token: string
  token_type: string
}

export interface UserMe {
  id: number
  email: string
  full_name: string
  phone?: string | null
  is_active: boolean
  is_staff: boolean
  roles: string[]
  permissions: string[]
}

export interface Customer {
  id: number
  first_name: string
  last_name: string
  full_name: string
  phone: string
  email?: string | null
  alternate_phone?: string | null
  id_number?: string | null
  address_line?: string | null
  city?: string | null
  notes?: string | null
  segment?: string | null
  is_active: boolean
  created_at: string
  updated_at: string
  vehicle_count: number
}

export interface CustomerListResponse {
  items: Customer[]
  total: number
  page: number
  page_size: number
}

export interface Vehicle {
  id: number
  customer_id: number
  registration_number: string
  make: string
  model: string
  year?: number | null
  colour?: string | null
  vin?: string | null
  engine_number?: string | null
  fuel_type?: string | null
  transmission?: string | null
  current_mileage?: number | null
  insurance_expiry?: string | null
  notes?: string | null
  is_active: boolean
  created_at: string
  updated_at: string
  customer_name?: string | null
}

export interface VehicleListResponse {
  items: Vehicle[]
  total: number
  page: number
  page_size: number
}

export interface ApiError {
  code?: string
  message?: string
  details?: unknown
  detail?: unknown
}
