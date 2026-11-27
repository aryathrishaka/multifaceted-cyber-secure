
from flask import Blueprint, abort, current_app, g, render_template, request, session
from database import insert, select, update
from pathlib import Path
import uuid
import warnings

from PIL import Image, UnidentifiedImageError
import numpy as np
from functools import lru_cache


@lru_cache(maxsize=1)
def domain_extractor():
    import tldextract
    return tldextract.TLDExtract(suffix_list_urls=(), cache_dir=None)


user=Blueprint('user',__name__)


@user.route('/user_home')
def user_home():
    return render_template("user_home.html")


@user.route('/user_upload_image', methods=['post', 'get'])
def user_upload_image():
    data = {}

    # Fetch existing images for the current user
    rt = "select * from image where user_id=%s"
    data['view'] = select(rt, (session['user_id'],))

    if 'sub' in request.form:
        photo = request.files['img']

        # Generate unique filename
        filename = uuid.uuid4().hex + ".png"
        directory = Path(current_app.instance_path) / "uploads"
        directory.mkdir(parents=True, exist_ok=True)
        path = directory / filename
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("error", Image.DecompressionBombWarning)
                with Image.open(photo.stream, formats=["PNG", "JPEG", "WEBP"]) as original:
                    if original.width * original.height > 12_000_000:
                        abort(413)
                    is_fake = detect_fake_image(original)
                    pixels = original.convert("RGB")
                    pixels.info.clear()
                    g.pending_upload = path
                    pixels.save(path, format="PNG")
        except (OSError, UnidentifiedImageError, Image.DecompressionBombError, Image.DecompressionBombWarning):
            abort(400)

        result = "Fake" if is_fake else "Real"

        # Insert record with detection result
        u = "insert into image values(null,%s,%s,%s)"
        insert(u, (session['user_id'], filename, result))

        return """<script>alert('Image uploaded and analyzed successfully');window.location='/user_upload_image'</script>"""

    return render_template('user_upload_image.html', data=data)

# Function to detect if an image is fake
def detect_fake_image(image):
    """Compare the mean entropy of the first three channels with the original cutoff."""
    pixels = np.asarray(image)
    if pixels.ndim != 3 or pixels.shape[2] < 3:
        return False
    entropies = []
    for channel in range(3):
        counts = np.histogram(pixels[:, :, channel], bins=256)[0]
        probabilities = counts[counts > 0] / counts.sum()
        entropies.append(-np.sum(probabilities * np.log(probabilities)))
    return bool(np.mean(entropies) < 5.0)


@user.route('/user_upload_email', methods=['post', 'get'])
def user_upload_email():
    data = {}

    # Fetch existing emails for the current user
    rt = "select * from emails where user_id=%s"
    data['view'] = select(rt, (session['user_id'],))

    if 'sub' in request.form:
        email = request.form['email']

        # Check if the email is fake with improved validation
        validation_result = improved_validate_email(email)

        # Insert email with validation result
        u = "insert into emails values(null,%s,%s,%s)"
        insert(u, (session['user_id'], email, validation_result))

        return """<script>alert('Email validation completed: ' + '%s');window.location='/user_upload_email'</script>""" % validation_result

    return render_template('user_upload_email.html', data=data)

def improved_validate_email(email):
    """
    More rigorous email validation that's better at catching fake addresses

    Args:
        email (str): Email address to validate

    Returns:
        str: "Fake" or "Real" based on validation results
    """
    import re

    # Check basic format
    basic_regex = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    if not re.match(basic_regex, email):
        return "Fake"

    # Split email into local part and domain
    try:
        local_part, domain = email.rsplit('@', 1)
    except ValueError:
        return "Fake"

    # Extended list of disposable and fake email domains
    fake_domains = [
        'tempmail', 'throwawaymail', 'mailinator', 'guerrillamail', 'yopmail',
        'temp-mail', 'fakeinbox', '10minutemail', 'trashmail', 'getnada',
        'dispostable', 'mailnesia', 'sharklasers', 'grr', 'maildrop',
        'harakirimail', 'mailcatch', 'tempinbox', 'discard', 'spambog',
        'mytrashmail', 'tempr', 'inboxalias', 'fakermail', 'fakemailgenerator',
        'emailfake', 'generator', 'tempemail', 'mohmal', 'tempmail', 'fakemail',
        'example.com', 'test.com', 'sample.com', 'invalid.com', 'fake.com'
    ]

    # Check for known fake domains
    if any(fake_domain in domain.lower() for fake_domain in fake_domains):
        return "Fake"

    # Check for suspicious local part patterns
    suspicious_patterns = [
        # Too short username
        r'^.{1,2}$',
        # All numbers
        r'^\d+$',
        # Test accounts
        r'^test',
        r'^sample',
        r'^user\d*$',
        r'^demo',
        r'^fake',
        r'^example',
        r'^[a-z]{3}[0-9]{4,}$',  # Like abc1234
        r'^admin$',
        # Random string patterns
        r'^[a-z]{8}$',  # Exactly 8 lowercase letters
        # Repetitive patterns
        r'^(.)\1{3,}',  # Same character repeated 4+ times
        # No vowels (often random strings)
        r'^[^aeiou]+$',
        # Many consecutive numbers
        r'\d{6,}',
    ]

    for pattern in suspicious_patterns:
        if re.match(pattern, local_part.lower()):
            return "Fake"

    # Check for disposable email service TLDs
    suspicious_tlds = ['.xyz', '.top', '.work', '.club', '.icu', '.fun']
    if any(domain.lower().endswith(tld) for tld in suspicious_tlds):
        return "Fake"

    # Check domain structure
    domain_parts = domain.split('.')

    # Check for very long subdomains (suspicious)
    if any(len(part) > 15 for part in domain_parts):
        return "Fake"

    # Check for nonsensical domain names (high consonant ratio)
    main_domain = domain_parts[0].lower()
    consonants = sum(1 for c in main_domain if c in 'bcdfghjklmnpqrstvwxyz')
    if len(main_domain) > 0 and consonants / len(main_domain) > 0.7:  # More than 70% consonants
        return "Fake"

    # Check for emails from free providers - these are often used for throwaway accounts
    # This is optional and might catch legitimate emails, so use with caution
    free_providers = ['gmail.com', 'yahoo.com', 'hotmail.com', 'outlook.com', 'protonmail.com']
    if domain.lower() in free_providers:
        # Additional checks for free provider emails
        if re.match(r'^[a-z]{6}\d{1,4}@', email.lower()):
            return "Fake"
        if re.match(r'.*\d{4,}@', email):  # Many trailing numbers
            return "Fake"

    # Additional checks for enterprise emails
    if not domain.lower() in free_providers:
        # Most corporate emails follow firstname.lastname pattern or similar
        if not ('.' in local_part or '_' in local_part):
            if len(local_part) > 12:  # Long single-word username
                return "Fake"

    # Passed all checks
    return "Real"


@user.route('/user_upload_site', methods=['post', 'get'])
def user_upload_site():
    data = {}

    # Fetch existing sites for the current user
    rt = "select * from sites where user_id=%s"
    data['view'] = select(rt, (session['user_id'],))

    if 'sub' in request.form:
        url = request.form['url']

        # Validate if the URL is legitimate or fake
        validation_result = validate_url(url)

        # Insert URL with validation result
        u = "insert into sites values(null,%s,%s,%s)"
        insert(u, (session['user_id'], url, validation_result))

        return """<script>alert('URL validation completed: ' + '%s');window.location='/user_upload_site'</script>""" % validation_result

    return render_template('user_upload_site.html', data=data)

def validate_url(url):
    """
    Validate if a URL is legitimate or potentially malicious/fake.

    Args:
        url (str): The URL to validate

    Returns:
        str: "Fake" if the URL is suspicious, "Real" if it appears legitimate
    """
    import re
    import urllib.parse
    import socket

    # Basic URL format validation
    url_regex = r'^(https?:\/\/)?(www\.)?[-a-zA-Z0-9@:%._\+~#=]{1,256}\.[a-zA-Z0-9()]{1,6}\b([-a-zA-Z0-9()@:%_\+.~#?&//=]*)$'
    if not re.match(url_regex, url):
        return "Fake"

    # Add http:// prefix if missing (for further processing)
    if not url.startswith(('http://', 'https://')):
        url = 'http://' + url

    # Parse the URL
    try:
        parsed_url = urllib.parse.urlparse(url)
        domain = parsed_url.netloc

        # Remove www. if present
        if domain.startswith('www.'):
            domain = domain[4:]

        # Extract components using tldextract to handle subdomains properly
        extracted = domain_extractor()(domain)
        domain_name = extracted.domain
        tld = extracted.suffix

        # Check if domain is too long (suspicious)
        if len(domain) > 50:
            return "Fake"

        # Check for invalid TLDs
        valid_tlds = ['com', 'org', 'net', 'edu', 'gov', 'mil', 'io', 'co', 'me', 'info', 'biz',
                      'dev', 'us', 'uk', 'ca', 'au', 'de', 'jp', 'fr', 'in', 'it', 'ru', 'br',
                      'es', 'nl']

        if tld not in valid_tlds and not any(tld.endswith('.' + ctld) for ctld in valid_tlds):
            return "Fake"

        # Check for suspicious patterns in domain name
        suspicious_patterns = [
            r'\d{5,}',  # Many consecutive numbers
            r'[a-zA-Z0-9]{15,}',  # Very long string without separators
            r'(xn--)',  # Punycode domains (can be legitimate but often used in phishing)
            r'(paypal|apple|microsoft|google|facebook|amazon|netflix|gmail|outlook|hotmail|yahoo)\-',  # Brand name with hyphen
            r'(secure|login|signin|banking|account|verify)\d+',  # Security terms with numbers
            r'((pay){2,}|(log){2,}|(sign){2,}|(bank){2,}|(acc){2,})',  # Repeated security terms
        ]

        for pattern in suspicious_patterns:
            if re.search(pattern, domain_name.lower()):
                return "Fake"

        # Check for obviously fake TLDs
        fake_tlds = ['tk', 'ml', 'ga', 'cf', 'gq', 'xyz']
        if any(tld == fake_tld for fake_tld in fake_tlds):
            return "Suspicious"

        # Check for excessive subdomains
        if domain.count('.') > 3:
            return "Suspicious"

        # Check for excessive path length
        if len(parsed_url.path) > 100:
            return "Suspicious"

        # Check for IP address in domain (often suspicious)
        ip_regex = r'^(\d{1,3}\.){3}\d{1,3}$'
        if re.match(ip_regex, domain):
            return "Fake"

        # Check for excessive number of query parameters
        if len(parsed_url.query) > 100 or parsed_url.query.count('&') > 8:
            return "Suspicious"

        # Check for domain resolution (verify if domain actually exists)
        try:
            socket.gethostbyname(domain)
        except socket.gaierror:
            return "Fake"  # Domain doesn't resolve

        # Check for lookalike domains of popular websites
        popular_domains = ['google', 'facebook', 'amazon', 'apple', 'microsoft', 'netflix', 'paypal']
        for popular_domain in popular_domains:
            # Check for typosquatting (e.g., g00gle instead of google)
            if popular_domain != domain_name.lower() and popular_domain.replace('o', '0') == domain_name.lower().replace('o', '0'):
                return "Fake"

            # Check for character substitution
            similarity = 0
            for a, b in zip(popular_domain, domain_name.lower()):
                if a == b:
                    similarity += 1

            if popular_domain != domain_name.lower() and len(popular_domain) > 5 and similarity / len(popular_domain) > 0.8:
                return "Fake"

        # URL passed all checks
        return "Real"

    except Exception as e:

        return "Unknown"  # Error during validation


@user.route('/user_send_feedback',methods=['post', 'get'])

def user_send_feedback():
    data={}

    rt = "select * from complaint where user_id=%s"
    data['view']=select(rt, (session['user_id'],))


    if 'sub' in request.form:
        feedback=request.form['feedback']

        u = "insert into complaint values(null,%s,%s,%s,curdate())"
        insert(u, (session['user_id'],feedback,'pending'))
        return """<script>alert(' insertion completed');window.location='/user_send_feedback'</script>"""


    return render_template('user_send_feedback.html',data=data)


@user.route('/user_view_mail_message')

def user_view_mail_message():
    data={}
    eid=request.args['eid']
    rt = "select * from message inner join cyber_team using(cyberteam_id) join emails a on a.email_id=message.detect_id where detect_id=%s and type='email' and a.user_id=%s"
    data['view']=select(rt, (eid, session['user_id']))


    return render_template('user_view_mail_message.html',data=data)


@user.route('/user_send_mailreply',methods=['post', 'get'])

def user_send_mailreply():
    data={}

    mid=request.args['mid']
    require_owned_message(mid)


    if 'sub' in request.form:
        reply=request.form['reply']


        ion = "update message set reply=%s where message_id=%s"
        update(ion, (reply,mid))
        return """<script>alert('replayed completed');window.location='/user_home'</script>"""


    return render_template('user_send_mailreply.html',data=data)


@user.route('/user_view_image_message')

def user_view_image_message():
    data={}
    eid=request.args['eid']
    rt = "select * from message inner join cyber_team using(cyberteam_id) join image a on a.images_id=message.detect_id where detect_id=%s and type='image' and a.user_id=%s"
    data['view']=select(rt, (eid, session['user_id']))


    return render_template('user_view_image_message.html',data=data)


@user.route('/user_view_url_message')

def user_view_url_message():
    data={}
    eid=request.args['eid']
    rt = "select * from message inner join cyber_team using(cyberteam_id) join sites a on a.sites_id=message.detect_id where detect_id=%s and type='site' and a.user_id=%s"
    data['view']=select(rt, (eid, session['user_id']))


    return render_template('user_view_url_message.html',data=data)


@user.route('/user_view_action')

def user_view_action():
    data={}
    mid=request.args['mid']
    require_owned_message(mid)
    rt = "select * from action where message_id=%s"
    data['view']=select(rt, (mid,))


    return render_template('user_view_action.html',data=data)


@user.route('/user_rate_cyber',methods=['post', 'get'])

def user_rate_cyber():
    data={}

    mid=request.args['mid']

    rt = "select * from rating where cyberteam_id=%s and user_id=%s"
    data['view']=select(rt, (mid, session['user_id']))


    if 'sub' in request.form:
        rating=request.form['rating']
        review=request.form['review']

        u = "insert into rating values(null,%s,%s,%s,%s,curdate())"
        insert(u, (mid,session['user_id'],rating,review))
        return """<script>alert('rate insertion completed');window.location='/user_home'</script>"""


    return render_template('user_rate_cyber.html',data=data)

def require_owned_message(mid):
    rows = select("""
        SELECT m.message_id FROM message m
        LEFT JOIN sites s ON m.type='site' AND m.detect_id=s.sites_id
        LEFT JOIN emails e ON m.type='email' AND m.detect_id=e.email_id
        LEFT JOIN image i ON m.type='image' AND m.detect_id=i.images_id
        WHERE m.message_id=%s AND COALESCE(s.user_id,e.user_id,i.user_id)=%s
    """, (mid, session['user_id']))
    if not rows:
        abort(404)
