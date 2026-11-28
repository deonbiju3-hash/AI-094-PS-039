# 15. Requirements Traceability Matrix (RTM)

| Requirement ID | Business Rule ID | Subsystem Module | Responsible Member | Algorithm Ref | Test Case ID |
|---|---|---|---|---|---|
| **REQ-RES-001** | `BR-RES-001` | `core.restaurant` | Deon Biju | Sec 9.1 | `TC-RES-001` |
| **REQ-RES-002** | `BR-ORD-002` | `core.restaurant` | Deon Biju | Sec 9.1 | `TC-PKG-001`, `TC-PKG-002` |
| **REQ-ORD-001** | `BR-ORD-001` | `core.order` | Deon Biju | Sec 9.1 | `TC-ORD-001` |
| **REQ-ORD-002** | `BR-ORD-003` | `core.order` | Deon Biju | Sec 9.1 | `TC-DSC-001` |
| **REQ-ORD-003** | `BR-ORD-003` | `core.order` | Deon Biju | Sec 9.1 | `TC-DSC-001` |
| **REQ-ORD-004** | `BR-ORD-004` | `core.order` | Deon Biju | Sec 9.1 | `TC-COM-004` |
| **REQ-COM-001** | `BR-COM-001` | `financial.commission` | Don Davis | Sec 9.2 | `TC-COM-001` |
| **REQ-COM-002** | `BR-COM-002` | `financial.commission` | Don Davis | Sec 9.2 | `TC-COM-002`, `TC-COM-003` |
| **REQ-COM-003** | `BR-COM-004` | `financial.commission` | Don Davis | Sec 9.2 | `TC-COM-004`, `TC-COM-005` |
| **REQ-COM-004** | `BR-ORD-004` | `financial.commission` | Don Davis | Sec 9.1 | `TC-PKG-001` |
| **REQ-TAX-001** | `BR-TAX-001` | `financial.tax` | Don Davis | Sec 9.2 | `TC-TAX-001` |
| **REQ-TAX-002** | `BR-TAX-002` | `financial.tax` | Don Davis | Sec 9.2 | `TC-TAX-002` |
| **REQ-TAX-003** | `BR-TAX-003` | `financial.tax` | Don Davis | Sec 9.2 | `TC-TAX-003` |
| **REQ-OUT-001** | `BR-OUT-001` | `financial.outcomes` | Don Davis | Sec 9.2 | `TC-OUT-001` |
| **REQ-OUT-002** | `BR-OUT-002` | `financial.outcomes` | Don Davis | Sec 9.2 | `TC-OUT-002` |
| **REQ-OUT-003** | `BR-OUT-003` | `financial.outcomes` | Don Davis | Sec 9.2 | `TC-OUT-003` |
| **REQ-OUT-004** | `BR-OUT-004` | `financial.outcomes` | Don Davis | Sec 9.2 | `TC-REF-001` to `003` |
| **REQ-SET-001** | `BR-SET-001` | `settlement.weekly` | G Sidhartha | Sec 9.3 | `TC-SET-001` |
| **REQ-SET-002** | `BR-SET-002` | `settlement.weekly` | G Sidhartha | Sec 9.3 | `TC-SET-001` |
| **REQ-SET-003** | `BR-SET-005` | `settlement.weekly` | G Sidhartha | Sec 9.3 | `TC-SET-001`, `TC-SET-002` |
| **REQ-SET-004** | `BR-SET-003` | `settlement.weekly` | G Sidhartha | Sec 9.3 | `TC-SET-003` |
| **REQ-SET-005** | `BR-SET-004` | `settlement.weekly` | G Sidhartha | Sec 9.3 | `TC-SET-003` |
| **REQ-SET-006** | `BR-SET-006` | `settlement.weekly` | G Sidhartha | Sec 9.3 | `TC-SET-004` |
| **REQ-REP-001** | `BR-REP-001` | `cli.orchestrator` | G Sidhartha | Sec 10.2 | `TC-REP-001` |
