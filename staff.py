
from flask import Blueprint, abort, render_template, request, session
from database import insert, select, update


staff=Blueprint('staff',__name__)


@staff.route('/staff_home')
def staff_home():
    return render_template("staff_home.html")


@staff.route('/staff_update_profile',methods=['post', 'get'])

def staff_update_profile():
    data={}


    yui = "select * from cyber_team where cyberteam_id=%s"
    data['up']=select(yui, (session['cyberteam_id'],))

    if 'up' in request.form:
        fname=request.form['fname']
        lname=request.form['lname']
        place=request.form['place']
        phone=request.form['phone']
        email=request.form['email']


        ion = "update cyber_team set fname=%s,lname=%s,place=%s,phone=%s,email=%s where cyberteam_id=%s"
        update(ion, (fname,lname,place,phone,email,session['cyberteam_id']))
        return """<script>alert('Updated completed');window.location='/staff_home'</script>"""


    return render_template('staff_update_profile.html',data=data)


@staff.route('/staff_view_user')
def staff_view_user():
    data={}
    rt="select * from user"
    data['view']=select(rt)


    return render_template('staff_view_user.html',data=data)


@staff.route('/staff_view_image')
def staff_view_image():
    data={}
    uid=request.args['uid']
    rt = "select * from image where user_id=%s and outs='Fake'"
    data['view']=select(rt, (uid,))


    return render_template('staff_view_image.html',data=data)


@staff.route('/staff_view_email')
def staff_view_email():
    data={}
    uid=request.args['uid']
    rt = "select * from emails where user_id=%s and outs='Fake'"
    data['view']=select(rt, (uid,))


    return render_template('staff_view_email.html',data=data)


@staff.route('/staff_view_site')
def staff_view_site():
    data={}
    uid=request.args['uid']
    rt = "select * from sites where user_id=%s and `out`='Fake'"

    data['view']=select(rt, (uid,))


    return render_template('staff_view_site.html',data=data)


@staff.route('/staff_site_mgs',methods=['post', 'get'])
def staff_site_mgs():
    data={}

    did=request.args['did']


    if 'action' in request.args:
        action=request.args['action']
        mid=request.args['mid']


    else:
        action=None

    if action in ('on', 'off') and request.method == 'POST':
        if not select("SELECT message_id FROM message WHERE message_id=%s AND detect_id=%s AND type=%s AND cyberteam_id=%s AND action='pending' FOR UPDATE",
                      (mid, did, 'site', session['cyberteam_id'])):
            abort(404)

    if action=='on' and request.method == 'POST':
        hj = "insert into action values(null,%s,'Action Taken')"
        insert(hj, (mid,))
        md = "update message set action='action' where message_id=%s"
        update(md, (mid,))
        return """<script>alert('Action Taken');window.location='/staff_view_user'</script>"""

    if action=='off' and request.method == 'POST':
        hj = "insert into action values(null,%s,'Action Drop')"
        insert(hj, (mid,))
        md = "update message set action='action' where message_id=%s"
        update(md, (mid,))
        return """<script>alert('Action Droped');window.location='/staff_view_user'</script>"""

    rt = "select * from message where detect_id=%s and type='site'"
    data['view']=select(rt, (did,))


    if 'sub' in request.form:
        msg=request.form['msg']

        u = "insert into message values(null,%s,%s,%s,%s,%s,'pending',curdate())"
        insert(u, (did,session['cyberteam_id'],'site',msg,'pending'))
        return """<script>alert(' insertion completed');window.location='/staff_view_user'</script>"""


    return render_template('staff_site_mgs.html',data=data)


@staff.route('/staff_email_mgs',methods=['post', 'get'])
def staff_email_mgs():
    data={}

    did=request.args['did']


    if 'action' in request.args:
        action=request.args['action']
        mid=request.args['mid']


    else:
        action=None

    if action in ('on', 'off') and request.method == 'POST':
        if not select("SELECT message_id FROM message WHERE message_id=%s AND detect_id=%s AND type=%s AND cyberteam_id=%s AND action='pending' FOR UPDATE",
                      (mid, did, 'email', session['cyberteam_id'])):
            abort(404)

    if action=='on' and request.method == 'POST':
        hj = "insert into action values(null,%s,'Action Taken')"
        insert(hj, (mid,))
        md = "update message set action='action' where message_id=%s"
        update(md, (mid,))
        return """<script>alert('Action Taken');window.location='/staff_view_user'</script>"""

    if action=='off' and request.method == 'POST':
        hj = "insert into action values(null,%s,'Action Drop')"
        insert(hj, (mid,))
        md = "update message set action='action' where message_id=%s"
        update(md, (mid,))
        return """<script>alert('Action Droped');window.location='/staff_view_user'</script>"""


    rt = "select * from message where detect_id=%s and type='email'"
    data['view']=select(rt, (did,))


    if 'sub' in request.form:
        msg=request.form['msg']

        u = "insert into message values(null,%s,%s,%s,%s,%s,'pending',curdate())"
        insert(u, (did,session['cyberteam_id'],'email',msg,'pending'))
        return """<script>alert(' insertion completed');window.location='/staff_view_user'</script>"""


    return render_template('staff_email_mgs.html',data=data)


@staff.route('/staff_image_mgs',methods=['post', 'get'])
def staff_image_mgs():
    data={}

    did=request.args['did']


    if 'action' in request.args:
        action=request.args['action']
        mid=request.args['mid']


    else:
        action=None

    if action in ('on', 'off') and request.method == 'POST':
        if not select("SELECT message_id FROM message WHERE message_id=%s AND detect_id=%s AND type=%s AND cyberteam_id=%s AND action='pending' FOR UPDATE",
                      (mid, did, 'image', session['cyberteam_id'])):
            abort(404)

    if action=='on' and request.method == 'POST':
        hj = "insert into action values(null,%s,'Action Taken')"
        insert(hj, (mid,))
        md = "update message set action='action' where message_id=%s"
        update(md, (mid,))
        return """<script>alert('Action Taken');window.location='/staff_view_user'</script>"""

    if action=='off' and request.method == 'POST':
        hj = "insert into action values(null,%s,'Action Drop')"
        insert(hj, (mid,))
        md = "update message set action='action' where message_id=%s"
        update(md, (mid,))
        return """<script>alert('Action Droped');window.location='/staff_view_user'</script>"""

    rt = "select * from message where detect_id=%s and type='image'"
    data['view']=select(rt, (did,))


    if 'sub' in request.form:
        msg=request.form['msg']

        u = "insert into message values(null,%s,%s,%s,%s,%s,'pending',curdate())"
        insert(u, (did,session['cyberteam_id'],'image',msg,'pending'))
        return """<script>alert(' insertion completed');window.location='/staff_view_user'</script>"""


    return render_template('staff_image_mgs.html',data=data)


@staff.route('/staff_view_rating',methods=['post','get'])
def staff_view_rating():
    data={}


    y = "select* from rating where cyberteam_id=%s"

    data['view']=select(y, (session['cyberteam_id'],))


    return render_template('staff_view_rating.html',data=data)
