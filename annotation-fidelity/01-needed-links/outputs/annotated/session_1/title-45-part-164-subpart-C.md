# Subpart C—Security Standards for the Protection of Electronic Protected Health Information

## § 164.302 Applicability.

**Rule (Security subpart scope) [@164C-app]:** A covered entity or business associate must comply with the applicable standards, implementation specifications, and requirements of this subpart with respect to electronic protected health information of a covered entity. [-> @160A-ce, @160A-ba, @160A-ephi (depends_on)]

## § 164.304 Definitions.

As used in this subpart, the following terms have the following meanings:

**Definition (Access defined) [@164C-access]:** Access means the ability or the means necessary to read, write, modify, or communicate data/information or otherwise use any system resource. (This definition applies to “access” as used in this subpart, not as used in subparts D or E of this part.)

**Definition (Administrative safeguards) [@164C-administrative]:** Administrative safeguards are administrative actions, and policies and procedures, to manage the selection, development, implementation, and maintenance of security measures to protect electronic protected health information and to manage the conduct of the covered entity's or business associate's workforce in relation to the protection of that information. [-> @160A-ephi, @160A-ce, @160A-ba, @160A-workforce (depends_on)]

**Definition (Authentication defined):** Authentication means the corroboration that a person is the one claimed.

**Definition (Availability defined) [@164C-availability]:** Availability means the property that data or information is accessible and useable upon demand by an authorized person.

**Definition (Confidentiality defined) [@164C-confidentiality]:** Confidentiality means the property that data or information is not made available or disclosed to unauthorized persons or processes.

**Definition (Encryption defined) [@164C-encryption]:** Encryption means the use of an algorithmic process to transform data into a form in which there is a low probability of assigning meaning without use of a confidential process or key.

**Definition (Facility defined) [@164C-facility]:** Facility means the physical premises and the interior and exterior of a building(s).

**Definition (Information system) [@164C-infosys]:** Information system means an interconnected set of information resources under the same direct management control that shares common functionality. A system normally includes hardware, software, information, data, applications, communications, and people.

**Definition (Integrity defined) [@164C-integrity]:** Integrity means the property that data or information have not been altered or destroyed in an unauthorized manner.

**Definition (Malicious software):** Malicious software means software, for example, a virus, designed to damage or disrupt a system.

**Definition (Password defined):** Password means confidential authentication information composed of a string of characters. [-> @definition:authentication-defined (depends_on)]

**Definition (Physical safeguards) [@164C-physical]:** Physical safeguards are physical measures, policies, and procedures to protect a covered entity's or business associate's electronic information systems and related buildings and equipment, from natural and environmental hazards, and unauthorized intrusion. [-> @160A-ce, @160A-ba, @164C-infosys (depends_on)]

**Definition (Security measures defined) [@164C-measures]:** Security or Security measures encompass all of the administrative, physical, and technical safeguards in an information system. [-> @164C-administrative, @164C-physical, @164C-technical (depends_on)]

**Definition (Security incident) [@164C-incident]:** Security incident means the attempted or successful unauthorized access, use, disclosure, modification, or destruction of information or interference with system operations in an information system. [-> @164C-access, @164C-infosys (depends_on)]

**Definition (Technical safeguards) [@164C-technical]:** Technical safeguards means the technology and the policy and procedures for its use that protect electronic protected health information and control access to it. [-> @160A-ephi, @164C-access (depends_on)]

**Definition (User defined) [@164C-user]:** User means a person or entity with authorized access. [-> @164C-access (depends_on)]

**Definition (Workstation defined) [@164C-workstation]:** Workstation means an electronic computing device, for example, a laptop or desktop computer, or any other device that performs similar functions, and electronic media stored in its immediate environment. [-> @160A-emedia (depends_on)]

## § 164.306 Security standards: General rules.

**Rule (General security duties) [@164C-general]:** (a) General requirements. Covered entities and business associates must do the following: [-> @164C-app, @160A-ce, @160A-ba (depends_on); @rule:protect-all-ephi, @rule:guard-against-threats, @rule:guard-against-misuse, @rule:workforce-compliance-duty (contains)]

**Rule (Protect all ePHI):** (1) Ensure the confidentiality, integrity, and availability of all electronic protected health information the covered entity or business associate creates, receives, maintains, or transmits. [-> @164C-confidentiality, @164C-integrity, @164C-availability, @160A-ephi, @160A-ce, @160A-ba (depends_on)]

**Rule (Guard against threats):** (2) Protect against any reasonably anticipated threats or hazards to the security or integrity of such information. [-> @164C-integrity (depends_on)]

**Rule (Guard against misuse):** (3) Protect against any reasonably anticipated uses or disclosures of such information that are not permitted or required under subpart E of this part. [-> @164E-general (depends_on)]

**Rule (Workforce compliance duty):** (4) Ensure compliance with this subpart by its workforce. [-> @160A-workforce (depends_on)]

**Rule (Flexible security approach):** (b) Flexibility of approach. (1) Covered entities and business associates may use any security measures that allow the covered entity or business associate to reasonably and appropriately implement the standards and implementation specifications as specified in this subpart. [-> @164C-general, @164C-measures (depends_on)]

**Rule (Security measure factors):** (2) In deciding which security measures to use, a covered entity or business associate must take into account the following factors: [-> @rule:flexible-security-approach, @160A-ce, @160A-ba, @160A-ephi (depends_on)]

(i) The size, complexity, and capabilities of the covered entity or business associate.

(ii) The covered entity's or the business associate's technical infrastructure, hardware, and software security capabilities.

(iii) The costs of security measures.

(iv) The probability and criticality of potential risks to electronic protected health information.

**Rule (Comply with standards) [@164C-standards]:** (c) Standards. A covered entity or business associate must comply with the applicable standards as provided in this section and in §§ 164.308, 164.310, 164.312, 164.314 and 164.316 with respect to all electronic protected health information. [-> @164C-general, @160A-ephi (depends_on)] [ref: @164C-administrative-lead, @164C-physical-lead, @164C-technical-lead, @164C-ba-contracts, @164C-policies-lead]

(d) Implementation specifications. In this subpart:

**Definition (Required or addressable) [@164C-required-addressable]:** (1) Implementation specifications are required or addressable. If an implementation specification is required, the word “Required” appears in parentheses after the title of the implementation specification. If an implementation specification is addressable, the word “Addressable” appears in parentheses after the title of the implementation specification. [-> @160A-ispec (depends_on)]

**Rule (Required specifications):** (2) When a standard adopted in § 164.308, § 164.310, § 164.312, § 164.314, or § 164.316 includes required implementation specifications, a covered entity or business associate must implement the implementation specifications. [-> @164C-required-addressable, @164C-standards, @160A-ce, @160A-ba (depends_on)] [ref: @164C-administrative-lead, @164C-physical-lead, @164C-technical-lead, @164C-ba-contracts, @164C-policies-lead]

**Rule (Addressable specifications):** (3) When a standard adopted in § 164.308, § 164.310, § 164.312, § 164.314, or § 164.316 includes addressable implementation specifications, a covered entity or business associate must— [-> @164C-required-addressable, @164C-standards, @160A-ce, @160A-ba (depends_on); @rule:assessing-reasonableness, @rule:implement-or-document-why-not (contains)] [ref: @164C-administrative-lead, @164C-physical-lead, @164C-technical-lead, @164C-ba-contracts, @164C-policies-lead]

**Rule (Assessing reasonableness):** (i) Assess whether each implementation specification is a reasonable and appropriate safeguard in its environment, when analyzed with reference to the likely contribution to protecting electronic protected health information; and [-> @160A-ephi (depends_on)]

**Rule (Implement or document why not):** (ii) As applicable to the covered entity or business associate— [-> @160A-ce, @160A-ba (depends_on)]

(A) Implement the implementation specification if reasonable and appropriate; or

(B) If implementing the implementation specification is not reasonable and appropriate—

$(1) Document why it would not be reasonable and appropriate to implement the implementation specification; and

$(2) Implement an equivalent alternative measure if reasonable and appropriate.

**Rule (Security maintenance):** (e) Maintenance. A covered entity or business associate must review and modify the security measures implemented under this subpart as needed to continue provision of reasonable and appropriate protection of electronic protected health information, and update documentation of such security measures in accordance with § 164.316(b)(2)(iii). [-> @164C-general, @rule:documentation-updates, @164C-measures, @160A-ephi (depends_on)]

## § 164.308 Administrative safeguards.

**Rule (Administrative safeguard duty) [@164C-administrative-lead]:** (a) A covered entity or business associate must, in accordance with § 164.306: [-> @164C-standards, @164C-administrative, @160A-ce, @160A-ba (depends_on)]

**Rule (Security management process) [@164C-security-mgmt]:** (1)(i) Standard: Security management process. Implement policies and procedures to prevent, detect, contain, and correct security violations. [-> @164C-administrative-lead (depends_on)]

(ii) Implementation specifications:

**Rule (Risk analysis duty):** (A) Risk analysis (Required). Conduct an accurate and thorough assessment of the potential risks and vulnerabilities to the confidentiality, integrity, and availability of electronic protected health information held by the covered entity or business associate. [-> @164C-security-mgmt, @164C-confidentiality, @164C-integrity, @164C-availability, @160A-ephi, @160A-ce, @160A-ba (depends_on)]

**Rule (Risk management duty):** (B) Risk management (Required). Implement security measures sufficient to reduce risks and vulnerabilities to a reasonable and appropriate level to comply with § 164.306(a). [-> @164C-security-mgmt, @rule:risk-analysis-duty, @164C-general, @164C-measures (depends_on)]

**Rule (Security sanction policy):** (C) Sanction policy (Required). Apply appropriate sanctions against workforce members who fail to comply with the security policies and procedures of the covered entity or business associate. [-> @164C-security-mgmt, @160A-workforce, @160A-ce, @160A-ba (depends_on)]

**Rule (System activity review):** (D) Information system activity review (Required). Implement procedures to regularly review records of information system activity, such as audit logs, access reports, and security incident tracking reports. [-> @164C-security-mgmt, @164C-infosys, @164C-access, @164C-incident (depends_on)]

**Rule (Security official duty):** (2) Standard: Assigned security responsibility. Identify the security official who is responsible for the development and implementation of the policies and procedures required by this subpart for the covered entity or business associate. [-> @164C-administrative-lead (depends_on)]

**Rule (Workforce security standard) [@164C-workforce-security]:** (3)(i) Standard: Workforce security. Implement policies and procedures to ensure that all members of its workforce have appropriate access to electronic protected health information, as provided under paragraph (a)(4) of this section, and to prevent those workforce members who do not have access under paragraph (a)(4) of this section from obtaining access to electronic protected health information. [-> @164C-administrative-lead, @164C-access-mgmt, @160A-workforce, @164C-access, @160A-ephi (depends_on)]

(ii) Implementation specifications:

**Rule (Workforce supervision):** (A) Authorization and/or supervision (Addressable). Implement procedures for the authorization and/or supervision of workforce members who work with electronic protected health information or in locations where it might be accessed. [-> @164C-workforce-security (depends_on)]

**Rule (Workforce clearance):** (B) Workforce clearance procedure (Addressable). Implement procedures to determine that the access of a workforce member to electronic protected health information is appropriate. [-> @164C-workforce-security (depends_on)]

**Rule (Access termination):** (C) Termination procedures (Addressable). Implement procedures for terminating access to electronic protected health information when the employment of, or other arrangement with, a workforce member ends or as required by determinations made as specified in paragraph (a)(3)(ii)(B) of this section. [-> @164C-workforce-security, @rule:workforce-clearance (depends_on)]

**Rule (Access management standard) [@164C-access-mgmt]:** (4)(i) Standard: Information access management. Implement policies and procedures for authorizing access to electronic protected health information that are consistent with the applicable requirements of subpart E of this part. [-> @164C-administrative-lead, @164E-general, @164C-access, @160A-ephi (depends_on)]

(ii) Implementation specifications:

**Rule (Isolate clearinghouse data) [@164C-isolate]:** (A) Isolating health care clearinghouse functions (Required). If a health care clearinghouse is part of a larger organization, the clearinghouse must implement policies and procedures that protect the electronic protected health information of the clearinghouse from unauthorized access by the larger organization. [-> @164C-access-mgmt, @160A-clearinghouse (depends_on)]

**Rule (Access authorization):** (B) Access authorization (Addressable). Implement policies and procedures for granting access to electronic protected health information, for example, through access to a workstation, transaction, program, process, or other mechanism. [-> @164C-access-mgmt, @164C-workstation (depends_on)]

**Rule (Access right modification):** (C) Access establishment and modification (Addressable). Implement policies and procedures that, based upon the covered entity's or the business associate's access authorization policies, establish, document, review, and modify a user's right of access to a workstation, transaction, program, or process. [-> @rule:access-authorization, @164C-access, @160A-ce, @160A-ba, @164C-user (depends_on)]

**Rule (Security awareness program) [@164C-training]:** (5)(i) Standard: Security awareness and training. Implement a security awareness and training program for all members of its workforce (including management). [-> @164C-administrative-lead, @160A-workforce (depends_on)]

(ii) Implementation specifications. Implement:

**Rule (Security reminders):** (A) Security reminders (Addressable). Periodic security updates. [-> @164C-training (depends_on)]

**Rule (Malware protection):** (B) Protection from malicious software (Addressable). Procedures for guarding against, detecting, and reporting malicious software. [-> @164C-training, @definition:malicious-software (depends_on)]

**Rule (Log-in monitoring):** (C) Log-in monitoring (Addressable). Procedures for monitoring log-in attempts and reporting discrepancies. [-> @164C-training (depends_on)]

**Rule (Password management):** (D) Password management (Addressable). Procedures for creating, changing, and safeguarding passwords. [-> @164C-training, @definition:password-defined (depends_on)]

**Rule (Incident procedures):** (6)(i) Standard: Security incident procedures. Implement policies and procedures to address security incidents. [-> @164C-administrative-lead, @164C-incident (depends_on)]

**Rule (Incident response reporting):** (ii) Implementation specification: Response and reporting (Required). Identify and respond to suspected or known security incidents; mitigate, to the extent practicable, harmful effects of security incidents that are known to the covered entity or business associate; and document security incidents and their outcomes. [-> @rule:incident-procedures, @160A-ce, @160A-ba (depends_on)]

**Rule (Contingency plan standard) [@164C-contingency]:** (7)(i) Standard: Contingency plan. Establish (and implement as needed) policies and procedures for responding to an emergency or other occurrence (for example, fire, vandalism, system failure, and natural disaster) that damages systems that contain electronic protected health information. [-> @164C-administrative-lead, @160A-ephi (depends_on)]

(ii) Implementation specifications:

**Rule (Data backup plan):** (A) Data backup plan (Required). Establish and implement procedures to create and maintain retrievable exact copies of electronic protected health information. [-> @164C-contingency (depends_on)]

**Rule (Disaster recovery plan):** (B) Disaster recovery plan (Required). Establish (and implement as needed) procedures to restore any loss of data. [-> @164C-contingency (depends_on)]

**Rule (Emergency mode plan):** (C) Emergency mode operation plan (Required). Establish (and implement as needed) procedures to enable continuation of critical business processes for protection of the security of electronic protected health information while operating in emergency mode. [-> @164C-contingency (depends_on)]

**Rule (Contingency plan testing):** (D) Testing and revision procedures (Addressable). Implement procedures for periodic testing and revision of contingency plans. [-> @164C-contingency (depends_on)]

**Rule (Criticality analysis):** (E) Applications and data criticality analysis (Addressable). Assess the relative criticality of specific applications and data in support of other contingency plan components. [-> @164C-contingency (depends_on)]

**Rule (Periodic evaluation):** (8) Standard: Evaluation. Perform a periodic technical and nontechnical evaluation, based initially upon the standards implemented under this rule and, subsequently, in response to environmental or operational changes affecting the security of electronic protected health information, that establishes the extent to which a covered entity's or business associate's security policies and procedures meet the requirements of this subpart. [-> @164C-administrative-lead, @160A-ephi (depends_on)]

**Rule (Assurances from associates) [@164C-ba-assurance]:** (b)(1) Business associate contracts and other arrangements. A covered entity may permit a business associate to create, receive, maintain, or transmit electronic protected health information on the covered entity's behalf only if the covered entity obtains satisfactory assurances, in accordance with § 164.314(a), that the business associate will appropriately safeguard the information. [-> @164C-administrative-lead, @160A-ephi (depends_on)] [ref: @164C-ba-contracts]

**Exception (No direct sub assurances):** A covered entity is not required to obtain such satisfactory assurances from a business associate that is a subcontractor. [-> @164C-ba-assurance (qualifies); @160A-ce, @160A-ba, @160A-sub (depends_on)]

**Rule (Assurances from subcontractors) [@164C-sub-assurance]:** (2) A business associate may permit a business associate that is a subcontractor to create, receive, maintain, or transmit electronic protected health information on its behalf only if the business associate obtains satisfactory assurances, in accordance with § 164.314(a), that the subcontractor will appropriately safeguard the information. [-> @164C-administrative-lead, @160A-sub, @160A-ephi (depends_on)] [ref: @164C-ba-contracts]

**Rule (Written security contract):** (3) Implementation specifications: Written contract or other arrangement (Required). Document the satisfactory assurances required by paragraph (b)(1) or (b)(2) of this section through a written contract or other arrangement with the business associate that meets the applicable requirements of § 164.314(a). [-> @164C-ba-assurance, @164C-sub-assurance, @160A-ba (depends_on)] [ref: @164C-ba-contracts]

## § 164.310 Physical safeguards.

**Rule (Physical safeguard duty) [@164C-physical-lead]:** A covered entity or business associate must, in accordance with § 164.306: [-> @164C-standards, @164C-physical, @160A-ce, @160A-ba (depends_on)]

**Rule (Facility access controls) [@164C-facility-access]:** (a)(1) Standard: Facility access controls. Implement policies and procedures to limit physical access to its electronic information systems and the facility or facilities in which they are housed, while ensuring that properly authorized access is allowed. [-> @164C-physical-lead, @164C-facility, @164C-access, @164C-infosys (depends_on)]

(2) Implementation specifications:

**Rule (Contingency facility access):** (i) Contingency operations (Addressable). Establish (and implement as needed) procedures that allow facility access in support of restoration of lost data under the disaster recovery plan and emergency mode operations plan in the event of an emergency. [-> @164C-facility-access, @rule:disaster-recovery-plan, @rule:emergency-mode-plan (depends_on)]

**Rule (Facility security plan):** (ii) Facility security plan (Addressable). Implement policies and procedures to safeguard the facility and the equipment therein from unauthorized physical access, tampering, and theft. [-> @164C-facility-access (depends_on)]

**Rule (Facility access validation):** (iii) Access control and validation procedures (Addressable). Implement procedures to control and validate a person's access to facilities based on their role or function, including visitor control, and control of access to software programs for testing and revision. [-> @164C-facility-access (depends_on)]

**Rule (Facility repair records):** (iv) Maintenance records (Addressable). Implement policies and procedures to document repairs and modifications to the physical components of a facility which are related to security (for example, hardware, walls, doors, and locks). [-> @164C-facility-access (depends_on)]

**Rule (Workstation use standard):** (b) Standard: Workstation use. Implement policies and procedures that specify the proper functions to be performed, the manner in which those functions are to be performed, and the physical attributes of the surroundings of a specific workstation or class of workstation that can access electronic protected health information. [-> @164C-physical-lead, @164C-workstation, @164C-access, @160A-ephi (depends_on)]

**Rule (Workstation protection):** (c) Standard: Workstation security. Implement physical safeguards for all workstations that access electronic protected health information, to restrict access to authorized users. [-> @164C-physical-lead, @164C-workstation, @164C-access, @160A-ephi, @164C-user (depends_on)]

**Rule (Device and media controls) [@164C-media-controls]:** (d)(1) Standard: Device and media controls. Implement policies and procedures that govern the receipt and removal of hardware and electronic media that contain electronic protected health information into and out of a facility, and the movement of these items within the facility. [-> @164C-physical-lead, @160A-emedia, @160A-ephi, @164C-facility (depends_on)]

(2) Implementation specifications:

**Rule (Disposal procedures):** (i) Disposal (Required). Implement policies and procedures to address the final disposition of electronic protected health information, and/or the hardware or electronic media on which it is stored. [-> @164C-media-controls (depends_on)]

**Rule (Media re-use removal):** (ii) Media re-use (Required). Implement procedures for removal of electronic protected health information from electronic media before the media are made available for re-use. [-> @164C-media-controls (depends_on)]

**Rule (Hardware movement log):** (iii) Accountability (Addressable). Maintain a record of the movements of hardware and electronic media and any person responsible therefore. [-> @164C-media-controls (depends_on)]

**Rule (Backup before moving):** (iv) Data backup and storage (Addressable). Create a retrievable, exact copy of electronic protected health information, when needed, before movement of equipment. [-> @164C-media-controls (depends_on)]

## § 164.312 Technical safeguards.

**Rule (Technical safeguard duty) [@164C-technical-lead]:** A covered entity or business associate must, in accordance with § 164.306: [-> @164C-standards, @164C-technical, @160A-ce, @160A-ba (depends_on)]

**Rule (Technical access control) [@164C-access-control]:** (a)(1) Standard: Access control. Implement technical policies and procedures for electronic information systems that maintain electronic protected health information to allow access only to those persons or software programs that have been granted access rights as specified in § 164.308(a)(4). [-> @164C-technical-lead, @164C-access-mgmt, @164C-access, @164C-infosys, @160A-ephi (depends_on)]

(2) Implementation specifications:

**Rule (Unique user identification):** (i) Unique user identification (Required). Assign a unique name and/or number for identifying and tracking user identity. [-> @164C-access-control, @164C-user (depends_on)]

**Rule (Emergency access procedure):** (ii) Emergency access procedure (Required). Establish (and implement as needed) procedures for obtaining necessary electronic protected health information during an emergency. [-> @164C-access-control (depends_on)]

**Rule (Automatic logoff):** (iii) Automatic logoff (Addressable). Implement electronic procedures that terminate an electronic session after a predetermined time of inactivity. [-> @164C-access-control (depends_on)]

**Rule (Encryption and decryption):** (iv) Encryption and decryption (Addressable). Implement a mechanism to encrypt and decrypt electronic protected health information. [-> @164C-access-control, @164C-encryption (depends_on)]

**Rule (Audit controls):** (b) Standard: Audit controls. Implement hardware, software, and/or procedural mechanisms that record and examine activity in information systems that contain or use electronic protected health information. [-> @164C-technical-lead, @164C-infosys, @160A-ephi (depends_on)]

**Rule (Integrity standard):** (c)(1) Standard: Integrity. Implement policies and procedures to protect electronic protected health information from improper alteration or destruction. [-> @164C-technical-lead, @164C-integrity, @160A-ephi (depends_on)]

**Rule (Integrity authentication):** (2) Implementation specification: Mechanism to authenticate electronic protected health information (Addressable). Implement electronic mechanisms to corroborate that electronic protected health information has not been altered or destroyed in an unauthorized manner. [-> @rule:integrity-standard (depends_on)]

**Rule (Person authentication):** (d) Standard: Person or entity authentication. Implement procedures to verify that a person or entity seeking access to electronic protected health information is the one claimed. [-> @164C-technical-lead, @164C-access, @160A-ephi (depends_on)]

**Rule (Transmission security) [@164C-transmission]:** (e)(1) Standard: Transmission security. Implement technical security measures to guard against unauthorized access to electronic protected health information that is being transmitted over an electronic communications network. [-> @164C-technical-lead, @164C-measures, @164C-access, @160A-ephi (depends_on)]

(2) Implementation specifications:

**Rule (Transmission integrity):** (i) Integrity controls (Addressable). Implement security measures to ensure that electronically transmitted electronic protected health information is not improperly modified without detection until disposed of. [-> @164C-transmission, @164C-integrity (depends_on)]

**Rule (Transmission encryption):** (ii) Encryption (Addressable). Implement a mechanism to encrypt electronic protected health information whenever deemed appropriate. [-> @164C-transmission, @164C-encryption (depends_on)]

## § 164.314 Organizational requirements.

**Rule (Security contract standard) [@164C-ba-contracts]:** (a)(1) Standard: Business associate contracts or other arrangements. The contract or other arrangement required by § 164.308(b)(3) must meet the requirements of paragraph (a)(2)(i), (a)(2)(ii), or (a)(2)(iii) of this section, as applicable. [-> @rule:written-security-contract, @160A-ba (depends_on)]

**Rule (Security contract terms):** (2) Implementation specifications (Required)—(i) Business associate contracts. The contract must provide that the business associate will— [-> @164C-ba-contracts (depends_on); @rule:contract-to-comply, @rule:contract-subcontractor-flowdown, @rule:contract-incident-reporting (contains)]

**Rule (Contract to comply):** (A) Comply with the applicable requirements of this subpart;

**Rule (Contract subcontractor flowdown):** (B) In accordance with § 164.308(b)(2), ensure that any subcontractors that create, receive, maintain, or transmit electronic protected health information on behalf of the business associate agree to comply with the applicable requirements of this subpart by entering into a contract or other arrangement that complies with this section; and [-> @164C-sub-assurance, @160A-sub, @160A-ephi, @160A-ba (depends_on)]

**Rule (Contract incident reporting):** (C) Report to the covered entity any security incident of which it becomes aware, including breaches of unsecured protected health information as required by § 164.410. [-> @164C-incident, @164D-ba-notify, @160A-ce, @164D-unsecured (depends_on)]

**Exception (Other arrangement compliance):** (ii) Other arrangements. The covered entity is in compliance with paragraph (a)(1) of this section if it has another arrangement in place that meets the requirements of § 164.504(e)(3). [-> @164C-ba-contracts (qualifies); @164E-baa-government, @164E-baa-legal-mandate, @164E-baa-lds, @160A-ce (depends_on)]

**Rule (Subcontractor contract terms):** (iii) Business associate contracts with subcontractors. The requirements of paragraphs (a)(2)(i) and (a)(2)(ii) of this section apply to the contract or other arrangement between a business associate and a subcontractor required by § 164.308(b)(4) in the same manner as such requirements apply to contracts or other arrangements between a covered entity and business associate. [-> @rule:security-contract-terms, @exception:other-arrangement-compliance, @164C-sub-assurance, @160A-ba, @160A-sub (depends_on)]

**Rule (Plan document safeguards):** (b)(1) Standard: Requirements for group health plans. Except when the only electronic protected health information disclosed to a plan sponsor is disclosed pursuant to § 164.504(f)(1)(ii) or (iii), or as authorized under § 164.508, a group health plan must ensure that its plan documents provide that the plan sponsor will reasonably and appropriately safeguard electronic protected health information created, received, maintained, or transmitted to or by the plan sponsor on behalf of the group health plan. [-> @164A-sponsor, @160A-ghp, @164E-gh-summary, @164E-gh-enroll, @164E-authz, @160A-ephi (depends_on)]

**Rule (Plan document provisions):** (2) Implementation specifications (Required). The plan documents of the group health plan must be amended to incorporate provisions to require the plan sponsor to— [-> @rule:plan-document-safeguards (depends_on); @rule:sponsor-safeguards, @rule:sponsor-separation-support, @rule:sponsor-agent-assurances, @rule:sponsor-incident-reporting (contains)]

**Rule (Sponsor safeguards):** (i) Implement administrative, physical, and technical safeguards that reasonably and appropriately protect the confidentiality, integrity, and availability of the electronic protected health information that it creates, receives, maintains, or transmits on behalf of the group health plan; [-> @164C-technical, @164C-confidentiality, @164C-integrity, @164C-availability, @160A-ephi, @160A-ghp (depends_on)]

**Rule (Sponsor separation support):** (ii) Ensure that the adequate separation required by § 164.504(f)(2)(iii) is supported by reasonable and appropriate security measures; [-> @164E-gh-separation, @164C-measures (depends_on)]

**Rule (Sponsor agent assurances):** (iii) Ensure that any agent to whom it provides this information agrees to implement reasonable and appropriate security measures to protect the information; and [-> @164C-measures (depends_on)]

**Rule (Sponsor incident reporting):** (iv) Report to the group health plan any security incident of which it becomes aware. [-> @160A-ghp, @164C-incident (depends_on)]

## § 164.316 Policies and procedures and documentation requirements.

**Rule (Policy documentation duty) [@164C-policies-lead]:** A covered entity or business associate must, in accordance with § 164.306: [-> @164C-standards, @160A-ce, @160A-ba (depends_on)]

**Rule (Security policies standard) [@164C-policies]:** (a) Standard: Policies and procedures. Implement reasonable and appropriate policies and procedures to comply with the standards, implementation specifications, or other requirements of this subpart, taking into account those factors specified in § 164.306(b)(2)(i), (ii), (iii), and (iv). [-> @164C-policies-lead, @rule:security-measure-factors (depends_on)]

**Exception (No excuse for violations):** This standard is not to be construed to permit or excuse an action that violates any other standard, implementation specification, or other requirements of this subpart. [-> @164C-policies (qualifies)]

**Rule (Changing security policies):** A covered entity or business associate may change its policies and procedures at any time, provided that the changes are documented and are implemented in accordance with this subpart. [-> @164C-policies, @160A-ce, @160A-ba (depends_on)]

**Rule (Security documentation) [@164C-doc-standard]:** (b)(1) Standard: Documentation. (i) Maintain the policies and procedures implemented to comply with this subpart in written (which may be electronic) form; and [-> @164C-policies-lead, @164C-policies (depends_on); @rule:record-required-actions (contains)]

**Rule (Record required actions):** (ii) If an action, activity or assessment is required by this subpart to be documented, maintain a written (which may be electronic) record of the action, activity, or assessment.

(2) Implementation specifications:

**Rule (Six-year security retention):** (i) Time limit (Required). Retain the documentation required by paragraph (b)(1) of this section for 6 years from the date of its creation or the date when it last was in effect, whichever is later. [-> @164C-doc-standard (depends_on)]

**Rule (Documentation availability):** (ii) Availability (Required). Make documentation available to those persons responsible for implementing the procedures to which the documentation pertains. [-> @164C-doc-standard (depends_on)]

**Rule (Documentation updates):** (iii) Updates (Required). Review documentation periodically, and update as needed, in response to environmental or operational changes affecting the security of the electronic protected health information. [-> @164C-doc-standard, @160A-ephi (depends_on)]

## § 164.318 Compliance dates for the initial implementation of the security standards.

**Rule (Health plan security date):** (a) Health plan. (1) A health plan that is not a small health plan must comply with the applicable requirements of this subpart no later than April 20, 2005. [-> @164C-app, @160A-shp, @160A-cdate, @160A-hp (depends_on)]

**Rule (Small plan security date):** (2) A small health plan must comply with the applicable requirements of this subpart no later than April 20, 2006. [-> @164C-app, @160A-shp (depends_on)]

**Rule (Clearinghouse security date):** (b) Health care clearinghouse. A health care clearinghouse must comply with the applicable requirements of this subpart no later than April 20, 2005. [-> @164C-app, @160A-clearinghouse (depends_on)]

**Rule (Provider security date):** (c) Health care provider. A covered health care provider must comply with the applicable requirements of this subpart no later than April 20, 2005. [-> @164C-app, @160A-provider (depends_on)]

## Appendix A to Subpart C of Part 164—Security Standards: Matrix

| Standards | Sections | Implementation Specifications (R) = Required, (A) = Addressable |
| --- | --- | --- |
| Administrative Safeguards |  |  |
| Security Management Process | 164.308(a)(1) | Risk Analysis (R) |
|  |  | Risk Management (R) |
|  |  | Sanction Policy (R) |
|  |  | Information System Activity Review (R) |
| Assigned Security Responsibility | 164.308(a)(2) | (R) |
| Workforce Security | 164.308(a)(3) | Authorization and/or Supervision (A) |
|  |  | Workforce Clearance Procedure |
|  |  | Termination Procedures (A) |
| Information Access Management | 164.308(a)(4) | Isolating Health care Clearinghouse Function (R) |
|  |  | Access Authorization (A) |
|  |  | Access Establishment and Modification (A) |
| Security Awareness and Training | 164.308(a)(5) | Security Reminders (A) |
|  |  | Protection from Malicious Software (A) |
|  |  | Log-in Monitoring (A) |
|  |  | Password Management (A) |
| Security Incident Procedures | 164.308(a)(6) | Response and Reporting (R) |
| Contingency Plan | 164.308(a)(7) | Data Backup Plan (R) |
|  |  | Disaster Recovery Plan (R) |
|  |  | Emergency Mode Operation Plan (R) |
|  |  | Testing and Revision Procedure (A) |
|  |  | Applications and Data Criticality Analysis (A) |
| Evaluation | 164.308(a)(8) | (R) |
| Business Associate Contracts and Other Arrangement | 164.308(b)(1) | Written Contract or Other Arrangement (R) |
| Physical Safeguards |  |  |
| Facility Access Controls | 164.310(a)(1) | Contingency Operations (A) |
|  |  | Facility Security Plan (A) |
|  |  | Access Control and Validation Procedures (A) |
|  |  | Maintenance Records (A) |
| Workstation Use | 164.310(b) | (R) |
| Workstation Security | 164.310(c) | (R) |
| Device and Media Controls | 164.310(d)(1) | Disposal (R) |
|  |  | Media Re-use (R) |
|  |  | Accountability (A) |
|  |  | Data Backup and Storage (A) |
| Technical Safeguards (see § 164.312) |  |  |
| Access Control | 164.312(a)(1) | Unique User Identification (R) |
|  |  | Emergency Access Procedure (R) |
|  |  | Automatic Logoff (A) |
|  |  | Encryption and Decryption (A) |
| Audit Controls | 164.312(b) | (R) |
| Integrity | 164.312(c)(1) | Mechanism to Authenticate Electronic Protected Health Information (A) |
| Person or Entity Authentication | 164.312(d) | (R) |
| Transmission Security | 164.312(e)(1) | Integrity Controls (A) |
|  |  | Encryption (A) |
