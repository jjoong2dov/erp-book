# 데이터 사전 (실제 DB에서 자동 생성)

## 사용자·권한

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

제약:

- `accounts_user_username_key` UNIQUE (username)

인덱스:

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

