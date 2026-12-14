# 데이터 사전 (실제 DB에서 자동 생성)

## 사용자·권한

### accounts_datascope

| 컬럼 | 자료형 | NULL | 기본값 |
|---|---|---|---|
| id | bigint | 아니오 |  |
| scope | character varying(4) | 아니오 | 'OWN'::character varying |
| user_id | bigint | 아니오 |  |

제약:

- `ck_data_scope` CHECK (((scope)::text = ANY ((ARRAY['OWN'::character varying, 'DEPT'::character varying, 'ALL'::character varying])::text[])))
- `accounts_datascope_user_id_e61d347c_fk_accounts_user_id` FOREIGN KEY (user_id) REFERENCES accounts_user(id) DEFERRABLE INITIALLY DEFERRED
- `accounts_datascope_user_id_key` UNIQUE (user_id)

### accounts_department

| 컬럼 | 자료형 | NULL | 기본값 |
|---|---|---|---|
| id | bigint | 아니오 |  |
| code | character varying(20) | 아니오 |  |
| name | character varying(100) | 아니오 |  |
| is_active | boolean | 아니오 | true |
| parent_id | bigint | 예 |  |

제약:

- `accounts_department_parent_id_1cf3cf29_fk_accounts_` FOREIGN KEY (parent_id) REFERENCES accounts_department(id) DEFERRABLE INITIALLY DEFERRED
- `accounts_department_code_key` UNIQUE (code)

인덱스:

- `accounts_department_code_ca047dbc_like` btree (code varchar_pattern_ops)
- `accounts_department_parent_id_1cf3cf29` btree (parent_id)

### accounts_user

| 컬럼 | 자료형 | NULL | 기본값 |
|---|---|---|---|
| id | bigint | 아니오 |  |
| password | character varying(128) | 아니오 |  |
| last_login | timestamp with time zone | 예 |  |
| is_superuser | boolean | 아니오 |  |
| username | character varying(150) | 아니오 |  |
| first_name | character varying(150) | 아니오 |  |
| last_name | character varying(150) | 아니오 |  |
| email | character varying(254) | 아니오 |  |
| is_staff | boolean | 아니오 |  |
| is_active | boolean | 아니오 |  |
| date_joined | timestamp with time zone | 아니오 |  |
| employee_no | character varying(20) | 예 |  |
| position_code | character varying(30) | 아니오 |  |
| retired_at | date | 예 |  |
| department_id | bigint | 예 |  |

제약:

- `accounts_user_department_id_8dc06840_fk_accounts_department_id` FOREIGN KEY (department_id) REFERENCES accounts_department(id) DEFERRABLE INITIALLY DEFERRED
- `accounts_user_employee_no_key` UNIQUE (employee_no)
- `accounts_user_username_key` UNIQUE (username)

인덱스:

- `accounts_user_department_id_8dc06840` btree (department_id)
- `accounts_user_employee_no_d3e7a8d1_like` btree (employee_no varchar_pattern_ops)
- `accounts_user_username_6088629e_like` btree (username varchar_pattern_ops)

### accounts_user_groups

| 컬럼 | 자료형 | NULL | 기본값 |
|---|---|---|---|
| id | bigint | 아니오 |  |
| user_id | bigint | 아니오 |  |
| group_id | integer | 아니오 |  |

제약:

- `accounts_user_groups_group_id_bd11a704_fk_auth_group_id` FOREIGN KEY (group_id) REFERENCES auth_group(id) DEFERRABLE INITIALLY DEFERRED
- `accounts_user_groups_user_id_52b62117_fk_accounts_user_id` FOREIGN KEY (user_id) REFERENCES accounts_user(id) DEFERRABLE INITIALLY DEFERRED
- `accounts_user_groups_user_id_group_id_59c0b32f_uniq` UNIQUE (user_id, group_id)

인덱스:

- `accounts_user_groups_group_id_bd11a704` btree (group_id)
- `accounts_user_groups_user_id_52b62117` btree (user_id)

### accounts_user_user_permissions

| 컬럼 | 자료형 | NULL | 기본값 |
|---|---|---|---|
| id | bigint | 아니오 |  |
| user_id | bigint | 아니오 |  |
| permission_id | integer | 아니오 |  |

제약:

- `accounts_user_user_p_permission_id_113bb443_fk_auth_perm` FOREIGN KEY (permission_id) REFERENCES auth_permission(id) DEFERRABLE INITIALLY DEFERRED
- `accounts_user_user_p_user_id_e4f0a161_fk_accounts_` FOREIGN KEY (user_id) REFERENCES accounts_user(id) DEFERRABLE INITIALLY DEFERRED
- `accounts_user_user_permi_user_id_permission_id_2ab516c2_uniq` UNIQUE (user_id, permission_id)

인덱스:

- `accounts_user_user_permissions_permission_id_113bb443` btree (permission_id)
- `accounts_user_user_permissions_user_id_e4f0a161` btree (user_id)

## 공통

### common_auditlog

| 컬럼 | 자료형 | NULL | 기본값 |
|---|---|---|---|
| id | bigint | 아니오 |  |
| action | character varying(30) | 아니오 |  |
| table | character varying(60) | 아니오 |  |
| row_id | bigint | 아니오 |  |
| before | jsonb | 예 |  |
| after | jsonb | 예 |  |
| at | timestamp with time zone | 아니오 |  |
| ip | inet | 예 |  |
| actor_id | bigint | 예 |  |

제약:

- `common_auditlog_actor_id_b5d8ed35_fk_accounts_user_id` FOREIGN KEY (actor_id) REFERENCES accounts_user(id) DEFERRABLE INITIALLY DEFERRED

인덱스:

- `common_auditlog_actor_id_b5d8ed35` btree (actor_id)
- `ix_audit_at` btree (at)
- `ix_audit_row` btree ("table", row_id)

### common_commoncode

| 컬럼 | 자료형 | NULL | 기본값 |
|---|---|---|---|
| id | bigint | 아니오 |  |
| code | character varying(30) | 아니오 |  |
| name | character varying(100) | 아니오 |  |
| sort | smallint | 아니오 | 0 |
| is_active | boolean | 아니오 | true |
| group_id | bigint | 아니오 |  |

제약:

- `common_commoncode_sort_check` CHECK ((sort >= 0))
- `common_commoncode_group_id_f03ebcee_fk_common_co` FOREIGN KEY (group_id) REFERENCES common_commoncodegroup(id) DEFERRABLE INITIALLY DEFERRED
- `uq_common_code` UNIQUE (group_id, code)

인덱스:

- `common_commoncode_group_id_f03ebcee` btree (group_id)

### common_commoncodegroup

| 컬럼 | 자료형 | NULL | 기본값 |
|---|---|---|---|
| id | bigint | 아니오 |  |
| code | character varying(30) | 아니오 |  |
| name | character varying(100) | 아니오 |  |

제약:

- `common_commoncodegroup_code_key` UNIQUE (code)

인덱스:

- `common_commoncodegroup_code_41772c20_like` btree (code varchar_pattern_ops)

### common_docsequence

| 컬럼 | 자료형 | NULL | 기본값 |
|---|---|---|---|
| id | bigint | 아니오 |  |
| doc_type | character varying(10) | 아니오 |  |
| year | smallint | 아니오 |  |
| last_no | integer | 아니오 | 0 |

제약:

- `common_docsequence_last_no_check` CHECK ((last_no >= 0))
- `common_docsequence_year_check` CHECK ((year >= 0))
- `uq_doc_sequence` UNIQUE (doc_type, year)

### common_requestkey

| 컬럼 | 자료형 | NULL | 기본값 |
|---|---|---|---|
| id | bigint | 아니오 |  |
| key | character varying(64) | 아니오 |  |
| created_at | timestamp with time zone | 아니오 |  |

제약:

- `common_requestkey_key_key` UNIQUE (key)

인덱스:

- `common_requestkey_key_b9ac9cd0_like` btree (key varchar_pattern_ops)

