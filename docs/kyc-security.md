# KYC Security

## Submission and Encryption

The secure API accepts:

- `POST /api/v1/kyc/submissions/upload`
- Multipart `file` plus `document_type`
- Raw PDF/JPEG/PNG bytes with `document_type` query parameter

The backend verifies signatures and limits file size before encryption.

## Encryption Design

- AES-256-GCM encrypts document bytes.
- Each document receives a random 32-byte data key.
- A random 12-byte nonce encrypts the document.
- The data key is wrapped with AES-GCM using `KYC_ENCRYPTION_KEY`.
- Ciphertext is uploaded to `kyc-documents` under `kyc/v1/`.
- Plaintext is not written to local disk by the upload path.

## Review and Access

- Queue and review metadata: SUPER_ADMIN
- Document retrieval: SUPER_ADMIN
- Approval/rejection: SUPER_ADMIN
- Cross-user access is denied
- Document responses use private/no-store headers
- Access attempts and decisions are audit logged

## Legacy Data

`POST /api/v1/kyc/submissions` remains a legacy reference-only endpoint. A client-provided reference is not proof that a document exists or belongs to the caller.

Legacy submissions cannot be approved through the secure review workflow until their original files and encryption compatibility are explicitly verified.
