 
REGULATORY_LIBRARY = {
 
    "cert_in_2022": {
 
        "title": "CERT-In Cybersecurity Directions 2022",
 
        "regulator": "CERT-In",
 
        "reference": "20(3)/2022-CERT-In",
 
        "published_date": "2022-04-28",
 
        "source_url": (
            "https://cert-in.org.in/PDF/"
            "CERT-In_Directions_70B_28.04.2022.pdf"
        ),
 
        "clauses": [
 
            {
                "reference": "(ii)",
                "text": (
                    "Covered organizations must report "
                    "cyber incidents listed in Annexure I "
                    "to CERT-In within 6 hours of noticing "
                    "them or receiving notification of them."
                )
            },
 
            {
                "reference": "(iv)",
                "text": (
                    "Covered organizations must retain "
                    "logs of all ICT systems securely "
                    "for a rolling period of 180 days "
                    "within Indian jurisdiction."
                )
            },
 
            {
                "reference": "(iii)",
                "text": (
                    "Covered organizations shall designate "
                    "and maintain a point of contact "
                    "for communications with CERT-In."
                )
            }
        ]
    },
 
    "rbi_governance_2023": {
 
        "title": "RBI IT Governance Directions 2023",
 
        "regulator": "RBI",
 
        "reference": (
            "DoS.CO.CSITEG/SEC.7/31.01.015/2023-24"
        ),
 
        "published_date": "2023-11-07",
 
        "source_url": (
            "https://www.rbi.org.in/Scripts/"
            "BS_ViewMasDirections.aspx?id=12562"
        ),
 
        "clauses": [
 
            {
                "reference": "15(a)",
                "text": (
                    "Regulated entities must implement "
                    "system logging and audit trails "
                    "for applications that access or "
                    "affect critical or sensitive information."
                )
            },
 
            {
                "reference": "19(c)",
                "text": (
                    "Regulated entities must implement "
                    "multi-factor authentication for "
                    "privileged users of critical systems "
                    "and for critical activities based "
                    "on risk assessment."
                )
            },
 
            {
                "reference": "15(c)",
                "text": (
                    "Regulated entities shall monitor "
                    "audit trails and system logs regularly "
                    "to identify unauthorized activity."
                )
            }
        ]
    },
 
    "sebi_cybersecurity_2023": {
 
        "title": "SEBI Cybersecurity Advisory 2023",
 
        "regulator": "SEBI",
 
        "reference": (
            "SEBI/HO/ITD/ITD_VAPT/P/CIR/2023/032"
        ),
 
        "published_date": "2023-02-22",
 
        "source_url": (
            "https://taxguru.in/sebi/"
            "advisory-sebi-regulated-entities-res-"
            "cybersecurity-practices.html"
        ),
 
        "clauses": [
 
            {
                "reference": "Annexure A - 4(iv)",
                "text": (
                    "Regulated entities should identify "
                    "and classify sensitive and personally "
                    "identifiable information and implement "
                    "encryption at rest and in transit."
                )
            },
 
            {
                "reference": "Annexure A - 6(ii)",
                "text": (
                    "Regulated entities should implement "
                    "multi-factor authentication for "
                    "internet-connected users, particularly "
                    "VPN, webmail and accounts accessing "
                    "critical systems."
                )
            },
 
            {
                "reference": "Annexure A - 4(i)",
                "text": (
                    "Regulated entities are advised to "
                    "prepare a detailed incident response plan."
                )
            }
        ]
    },
 
    "rbi_payments_2021": {
 
        "title": "RBI Digital Payment Security 2021",
 
        "regulator": "RBI",
 
        "reference": "RBI/2020-21/74",
 
        "published_date": "2021-02-18",
 
        "source_url": (
            "https://www.rbi.org.in/Scripts/"
            "BS_ViewMasDirections.aspx?id=12032"
        ),
 
        "clauses": [
 
            {
                "reference": "33",
                "text": (
                    "Regulated entities should implement "
                    "multi-factor authentication for "
                    "electronic payments and fund transfers "
                    "except where explicitly permitted "
                    "or relaxed."
                )
            },
 
            {
                "reference": "32",
                "text": (
                    "Regulated entities must mask sensitive "
                    "customer information such as account "
                    "and card numbers when transmitted "
                    "through SMS or email."
                )
            },
 
            {
                "reference": "35",
                "text": (
                    "Regulated entities should define "
                    "the maximum number of unsuccessful "
                    "authentication attempts before "
                    "blocking access to digital payment "
                    "services."
                )
            }
        ]
    }
}
 
 
def list_regulations():
 
    return [
        {
            "id": document_id,
            "title": document["title"],
            "regulator": document["regulator"],
            "reference": document["reference"],
            "published_date": document["published_date"],
            "source_url": document["source_url"],
            "clause_count": len(document["clauses"]),
            "source_type": "CURATED_SUMMARY"
        }
        for document_id, document
        in REGULATORY_LIBRARY.items()
    ]
 
 
def get_regulation(document_id):
 
    return REGULATORY_LIBRARY.get(document_id)
 