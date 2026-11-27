
from flask import Blueprint, render_template, request
from database import create_account, insert, select, update

admin=Blueprint('admin',__name__)

@admin.route('/admin_home')

def admin_home():
    return render_template('admin_home.html')


@admin.route('/admin_manage_staff',methods=['post', 'get'])

def admin_manage_staff():
    data={}

    rt="select * from cyber_team "
    data['view']=select(rt)


    if 'action' in request.args:
        action=request.args['action']
        login_id=request.args['aid']
    else:
        action=None

    if action=='update':
        yui = "select * from cyber_team where login_id=%s"
        data['up']=select(yui, (login_id,))

    if 'up' in request.form:
        fname=request.form['fname']
        lname=request.form['lname']
        place=request.form['place']
        phone=request.form['phone']
        email=request.form['email']


        ion = "update cyber_team set fname=%s,lname=%s,place=%s,phone=%s,email=%s where login_id=%s"
        update(ion, (fname,lname,place,phone,email,login_id))
        return """<script>alert('Updated completed');window.location='/admin_manage_staff'</script>"""

    if action=='delete' and request.method == 'POST':
        ji = "delete from login where login_id=%s and usertype='staff'"
        update(ji, (login_id,))
        vui = "delete from cyber_team where login_id=%s"
        update(vui, (login_id,))

    if 'sub' in request.form:
        fname=request.form['fname']
        lname=request.form['lname']
        place=request.form['place']
        phone=request.form['phone']
        email=request.form['email']
        uname=request.form['uname']
        password=request.form['password']

        lid = create_account(uname, password, "staff")

        iu = "insert into cyber_team values(null,%s,%s,%s,%s,%s,%s)"
        insert(iu, (lid,fname,lname,place,phone,email))
        return """<script>alert('Registration completed');window.location='/admin_manage_staff'</script>"""


    return render_template('admin_manage_staff.html',data=data)


@admin.route('/admin_view_user')
def admin_view_user():
    data={}
    rt="select * from user"
    data['view']=select(rt)


    return render_template('admin_view_user.html',data=data)


@admin.route('/admin_view_feedback')
def admin_view_feedback():
    data={}
    rt="select * from complaint inner join user using(user_id)"
    data['view']=select(rt)


    return render_template('admin_view_feedback.html',data=data)


@admin.route('/admin_send_feedbackreply',methods=['post', 'get'])

def admin_send_feedbackreply():
    data={}

    fid=request.args['fid']


    if 'sub' in request.form:
        reply=request.form['reply']


        ion = "update complaint set reply=%s where complaint_id=%s"
        update(ion, (reply,fid))
        return """<script>alert('replayed completed');window.location='/admin_view_feedback'</script>"""


    return render_template('admin_send_feedbackreply.html',data=data)


@admin.route('/admin_view_image')
def admin_view_image():
    data={}
    uid=request.args['uid']
    rt = "select * from image where user_id=%s"
    data['view']=select(rt, (uid,))


    return render_template('admin_view_image.html',data=data)


@admin.route('/admin_view_email')
def admin_view_email():
    data={}
    uid=request.args['uid']
    rt = "select * from emails where user_id=%s"
    data['view']=select(rt, (uid,))


    return render_template('admin_view_email.html',data=data)


@admin.route('/admin_view_site')
def admin_view_site():
    data={}
    uid=request.args['uid']
    rt = "select * from sites where user_id=%s"
    data['view']=select(rt, (uid,))


    return render_template('admin_view_site.html',data=data)
