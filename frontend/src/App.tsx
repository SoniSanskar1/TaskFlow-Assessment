import { useEffect, useMemo, useRef, useState } from 'react'
import { Button, Form, Input, InputNumber, Modal, message } from 'antd'
import { ApiError } from './api/apiClient'
import {
  Project,
  Task,
  TaskEvent,
  TaskStatus,
  createProject,
  createTask,
  deleteProject,
  getTaskEvents,
  listProjects,
  listProjectTasks,
  updateProject,
  updateTask,
  transitionTask as transitionTaskApi
} from './api/taskflow'
import { buildAlertContent } from './app/alerts'
import { mapApiValidationErrors, validatePriorityValue } from './app/formUtils'
import './styles.css'

type ProjectFormValues = {
  name: string
  description?: string
}

type TaskFormValues = {
  title: string
  description?: string
  priority?: number | null
}

type ProjectEditFormValues = {
  name: string
  description?: string
}

type TaskEditFormValues = {
  title: string
  description?: string
  priority: number
}

export default function App() {
  const [projects, setProjects] = useState<Project[]>([])
  const [isProjectFormOpen, setIsProjectFormOpen] = useState(false)
  const [selectedProjectId, setSelectedProjectId] = useState<number | null>(null)
  const [tasks, setTasks] = useState<Task[]>([])
  const [selectedTask, setSelectedTask] = useState<Task | null>(null)
  const [isTaskEditMode, setIsTaskEditMode] = useState(false)
  const [events, setEvents] = useState<TaskEvent[]>([])
  const [projectBeingEdited, setProjectBeingEdited] = useState<Project | null>(null)
  const [projectPendingDelete, setProjectPendingDelete] = useState<Project | null>(null)
  const [transitionTargetTask, setTransitionTargetTask] = useState<Task | null>(null)
  const [transitionToStatus, setTransitionToStatus] = useState<TaskStatus | null>(null)
  const [transitionReasonRequired, setTransitionReasonRequired] = useState(false)
  const [transitionReason, setTransitionReason] = useState('')

  const [projectForm] = Form.useForm<ProjectFormValues>()
  const [projectEditForm] = Form.useForm<ProjectEditFormValues>()
  const [taskForm] = Form.useForm<TaskFormValues>()
  const [taskEditForm] = Form.useForm<TaskEditFormValues>()
  const [messageApi, contextHolder] = message.useMessage()
  const latestTasksRequestRef = useRef(0)

  const selectedProject = useMemo(
    () => projects.find((p) => p.id === selectedProjectId) ?? null,
    [projects, selectedProjectId]
  )

  function asError(ex: unknown): Error {
    return ex instanceof Error ? ex : new Error(String(ex))
  }

  function notifyError(ex: unknown) {
    const err = asError(ex)
    const alert = buildAlertContent(err)
    const content = alert.code ? `${alert.title}: ${alert.reason} (${alert.code})` : `${alert.title}: ${alert.reason}`
    messageApi.error(content)
  }

  async function refreshProjects() {
    const data: Project[] = await listProjects()
    setProjects(data)
    setSelectedProjectId((current) => {
      if (current != null && data.some((project) => project.id === current)) {
        return current
      }
      const firstProject: Project | undefined = data[0]
      return firstProject?.id ?? null
    })
  }

  async function refreshTasks(projectId: number) {
    const requestId = latestTasksRequestRef.current + 1
    latestTasksRequestRef.current = requestId
    const data: Task[] = await listProjectTasks(projectId)
    if (requestId !== latestTasksRequestRef.current) return
    setTasks(data)
    setSelectedTask((current) => {
      if (!current) return current
      return data.find((task) => task.id === current.id) ?? null
    })
  }

  function getNextStatus(status: TaskStatus): TaskStatus | null {
    if (status === 'TODO') return 'IN_PROGRESS'
    if (status === 'IN_PROGRESS') return 'DONE'
    return null
  }

  function getPreviousStatus(status: TaskStatus): TaskStatus | null {
    if (status === 'DONE') return 'IN_PROGRESS'
    if (status === 'IN_PROGRESS') return 'TODO'
    return null
  }

  useEffect(() => {
    refreshProjects().catch((ex: unknown) => notifyError(ex))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  useEffect(() => {
    if (selectedProjectId == null) {
      setTasks([])
      setSelectedTask(null)
      setEvents([])
      return
    }

    setTasks([])
    setSelectedTask(null)
    setEvents([])
    refreshTasks(selectedProjectId).catch((ex: unknown) => notifyError(ex))
  }, [selectedProjectId])

  useEffect(() => {
    if (!selectedTask) return
    getTaskEvents(selectedTask.id)
      .then(setEvents)
      .catch((ex: unknown) => notifyError(ex))
  }, [selectedTask])

  useEffect(() => {
    if (!selectedTask) {
      taskEditForm.resetFields()
      setIsTaskEditMode(false)
      return
    }
    taskEditForm.setFieldsValue({
      title: selectedTask.title,
      description: selectedTask.description ?? '',
      priority: selectedTask.priority ?? 3
    })
  }, [selectedTask, taskEditForm])

  async function onCreateProject(values: ProjectFormValues) {
    const name = values.name.trim()
    const description = (values.description ?? '').trim()

    try {
      const created: Project = await createProject({ name, description: description || undefined })
      await refreshProjects()
      setSelectedProjectId(created.id)
      projectForm.resetFields()
      setIsProjectFormOpen(false)
      messageApi.success('Project created successfully')
    } catch (ex: unknown) {
      if (ex instanceof ApiError && ex.code === 'VALIDATION_ERROR') {
        const { fields } = mapApiValidationErrors(ex.details?.errors, ['name', 'description'])
        if (fields.length) {
          projectForm.setFields(fields)
          return
        }
      }
      notifyError(ex)
    }
  }

  async function onCreateTask(values: TaskFormValues) {
    if (!selectedProjectId) return

    const title = values.title.trim()
    const description = (values.description ?? '').trim()
    const priority = values.priority == null ? undefined : values.priority

    const payload: { title: string; description?: string; priority?: number } = {
      title,
      description: description || undefined
    }
    if (priority !== undefined) payload.priority = priority

    try {
      await createTask(selectedProjectId, payload)
      await refreshTasks(selectedProjectId)
      taskForm.resetFields()
      messageApi.success('Task created successfully')
    } catch (ex: unknown) {
      if (ex instanceof ApiError && ex.code === 'VALIDATION_ERROR') {
        const { fields, hasFormError } = mapApiValidationErrors(ex.details?.errors, ['title', 'description', 'priority'])

        if (fields.length) {
          taskForm.setFields(fields)
        }
        if (hasFormError) {
          messageApi.error('Validation failed. Please review the form values.')
        }
        if (fields.length || hasFormError) return
      }
      notifyError(ex)
    }
  }

  async function onUpdateProject(values: ProjectEditFormValues) {
    if (!projectBeingEdited) return

    const name = values.name.trim()
    const description = (values.description ?? '').trim()

    try {
      await updateProject(projectBeingEdited.id, { name, description: description || undefined })
      await refreshProjects()
      setProjectBeingEdited(null)
      messageApi.success('Project updated successfully')
    } catch (ex: unknown) {
      if (ex instanceof ApiError && ex.code === 'VALIDATION_ERROR') {
        const { fields } = mapApiValidationErrors(ex.details?.errors, ['name', 'description'])
        if (fields.length) {
          projectEditForm.setFields(fields)
          return
        }
      }
      notifyError(ex)
    }
  }

  async function onUpdateTask(values: TaskEditFormValues) {
    if (!selectedTask) return

    const title = values.title.trim()
    const description = (values.description ?? '').trim()
    const priority = values.priority

    try {
      const updated = await updateTask(selectedTask.id, {
        version: selectedTask.version,
        title,
        description: description || undefined,
        priority
      })
      if (selectedProjectId) await refreshTasks(selectedProjectId)
      setSelectedTask(updated)
      setIsTaskEditMode(false)
      messageApi.success('Task updated successfully')
    } catch (ex: unknown) {
      if (ex instanceof ApiError && ex.code === 'VALIDATION_ERROR') {
        const { fields, hasFormError } = mapApiValidationErrors(ex.details?.errors, ['title', 'description', 'priority'])
        if (fields.length) {
          taskEditForm.setFields(fields)
        }
        if (hasFormError) {
          messageApi.error('Validation failed. Please review the form values.')
        }
        if (fields.length || hasFormError) return
      }
      notifyError(ex)
    }
  }

  async function onConfirmDeleteProject() {
    if (!projectPendingDelete) return
    try {
      await deleteProject(projectPendingDelete.id)
      await refreshProjects()

      if (selectedProjectId === projectPendingDelete.id) {
        setSelectedProjectId(null)
        setTasks([])
        setSelectedTask(null)
        setIsTaskEditMode(false)
        setEvents([])
      }
      setProjectPendingDelete(null)
      messageApi.success('Project deleted successfully')
    } catch (ex: unknown) {
      notifyError(ex)
    }
  }

  function openProjectEdit(project: Project) {
    projectEditForm.setFieldsValue({
      name: project.name,
      description: project.description ?? ''
    })
    setProjectBeingEdited(project)
  }

  function openTransitionDialog(task: Task, toStatus: TaskStatus, reasonRequired: boolean) {
    setTransitionTargetTask(task)
    setTransitionToStatus(toStatus)
    setTransitionReasonRequired(reasonRequired)
    setTransitionReason('')
  }

  async function onConfirmTransition() {
    if (!transitionTargetTask || !transitionToStatus) return

    const reason = transitionReason.trim()
    if (transitionReasonRequired && !reason) {
      messageApi.error('Reason is required for rollback.')
      return
    }

    try {
      const updated: Task = await transitionTaskApi(transitionTargetTask.id, {
        version: transitionTargetTask.version,
        to_status: transitionToStatus,
        reason: reason || undefined
      })
      if (selectedProjectId) await refreshTasks(selectedProjectId)
      setSelectedTask(updated)
      setTransitionTargetTask(null)
      setTransitionToStatus(null)
      setTransitionReasonRequired(false)
      setTransitionReason('')
      messageApi.success('Task updated successfully')
    } catch (ex: unknown) {
      notifyError(ex)
    }
  }

  function onSelectTask(task: Task) {
    setSelectedTask(task)
    setIsTaskEditMode(false)
  }

  return (
    <div className="app-shell">
      {contextHolder}
      <h1 className="page-title">TaskFlow</h1>

      <div className="layout-grid">
        <section className="panel">
          <h2>Projects</h2>
          {projects.length ? (
            <ul className="list project-list">
              {projects.map((p) => (
                <li key={p.id} className="project-row">
                  <button
                    type="button"
                    onClick={() => {
                      setSelectedProjectId(p.id)
                      setSelectedTask(null)
                      setIsTaskEditMode(false)
                      setEvents([])
                    }}
                    className={`link-button project-select ${selectedProjectId === p.id ? 'is-active' : ''}`}
                  >
                    <span className="project-name">{p.name}</span>
                    <span className="project-subtitle">{p.description?.trim() || `Project #${p.id}`}</span>
                  </button>
                  <div className="project-actions">
                    <button
                      type="button"
                      className="btn btn-secondary btn-small"
                      onClick={(event) => {
                        event.stopPropagation()
                        openProjectEdit(p)
                      }}
                    >
                      Edit
                    </button>
                    <button
                      type="button"
                      className="btn btn-danger btn-small"
                      onClick={(event) => {
                        event.stopPropagation()
                        setProjectPendingDelete(p)
                      }}
                    >
                      Delete
                    </button>
                  </div>
                </li>
              ))}
            </ul>
          ) : (
            <p className="empty-state">No projects yet.</p>
          )}

          <Button
            className="btn ant-btn-custom"
            type="primary"
            onClick={() => {
              if (isProjectFormOpen) projectForm.resetFields()
              setIsProjectFormOpen((current) => !current)
            }}
          >
            {isProjectFormOpen ? 'Cancel' : 'New Project'}
          </Button>

          {isProjectFormOpen ? (
            <Form form={projectForm} layout="vertical" onFinish={onCreateProject} className="stack-sm project-form">
              <Form.Item label="Name" name="name" rules={[{ required: true, whitespace: true, message: 'Name is required' }]}>
                <Input placeholder="Name" />
              </Form.Item>
              <Form.Item label="Description" name="description">
                <Input placeholder="Description" />
              </Form.Item>
              <Button className="btn ant-btn-custom" type="primary" htmlType="submit">
                Create
              </Button>
            </Form>
          ) : null}

        </section>

        <section className="panel">
          <h2>Tasks {selectedProject ? `- ${selectedProject.name}` : ''}</h2>

          {selectedProjectId ? (
            <>
              <Form form={taskForm} layout="vertical" onFinish={onCreateTask} className="task-form ant-task-form">
                <Form.Item label="Title" name="title" rules={[{ required: true, whitespace: true, message: 'Title is required' }]}>
                  <Input placeholder="Title" />
                </Form.Item>

                <Form.Item label="Description" name="description">
                  <Input placeholder="Description" />
                </Form.Item>

                <Form.Item
                  label="Priority"
                  name="priority"
                  rules={[
                    {
                      validator: (_, value: number | null | undefined) => {
                        const error = validatePriorityValue(value)
                        return error ? Promise.reject(new Error(error)) : Promise.resolve()
                      }
                    }
                  ]}
                >
                  <InputNumber placeholder="Priority (optional)" precision={0} style={{ width: '100%' }} />
                </Form.Item>

                <Button className="btn ant-btn-custom" type="primary" htmlType="submit">
                  Add
                </Button>
              </Form>

              {tasks.length ? (
                <table className="table">
                  <thead>
                    <tr>
                      <th>Title</th>
                      <th>Description</th>
                      <th>Status</th>
                      <th>Priority</th>
                      <th>Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {tasks.map((t) => (
                      <tr
                        key={t.id}
                        className={selectedTask?.id === t.id ? 'task-row-selected' : ''}
                        onClick={() => onSelectTask(t)}
                      >
                        <td>
                          <button type="button" className="link-button" onClick={() => onSelectTask(t)}>
                            {t.title}
                          </button>
                        </td>
                        <td>{t.description?.trim() || '-'}</td>
                        <td>
                          <span className={`status-badge status-${t.status.toLowerCase()}`}>{t.status}</span>
                        </td>
                        <td>{t.priority}</td>
                        <td>
                          <div className="task-actions">
                            <button
                              type="button"
                              className="btn btn-secondary"
                              disabled={!getPreviousStatus(t.status)}
                              onClick={(event) => {
                                event.stopPropagation()
                                const toStatus = getPreviousStatus(t.status)
                                if (!toStatus) return
                                openTransitionDialog(t, toStatus, true)
                              }}
                            >
                              Revert
                            </button>
                            <button
                              type="button"
                              className="btn btn-secondary"
                              disabled={!getNextStatus(t.status)}
                              onClick={(event) => {
                                event.stopPropagation()
                                const toStatus = getNextStatus(t.status)
                                if (!toStatus) return
                                openTransitionDialog(t, toStatus, false)
                              }}
                            >
                              {t.status === 'TODO' ? 'Start' : t.status === 'IN_PROGRESS' ? 'Complete' : 'Done'}
                            </button>
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              ) : (
                <p className="empty-state">No tasks yet.</p>
              )}
            </>
          ) : (
            <p className="empty-state">Create a project to get started.</p>
          )}
        </section>

        <section className="panel">
          <div className="panel-header-row">
            <h2>Audit Trail</h2>
            {selectedTask ? (
              <button
                type="button"
                className="btn btn-secondary btn-small"
                onClick={() => setIsTaskEditMode((current) => !current)}
              >
                {isTaskEditMode ? 'Cancel' : 'Edit'}
              </button>
            ) : null}
          </div>
          {selectedTask ? (
            <>
              <div className="task-meta">
                <strong>{selectedTask.title}</strong>
                <div className="task-meta-subtitle">{selectedTask.description?.trim() || 'No description provided.'}</div>
                <div className="task-meta-subtitle">Task #{selectedTask.id} | v{selectedTask.version}</div>
              </div>
              {isTaskEditMode ? (
                <Form form={taskEditForm} layout="vertical" onFinish={onUpdateTask} className="stack-sm">
                  <Form.Item label="Title" name="title" rules={[{ required: true, whitespace: true, message: 'Title is required' }]}>
                    <Input placeholder="Task title" />
                  </Form.Item>
                  <Form.Item label="Description" name="description">
                    <Input.TextArea rows={3} placeholder="Task description" />
                  </Form.Item>
                  <Form.Item
                    label="Priority"
                    name="priority"
                    rules={[
                      {
                        validator: (_, value: number | null | undefined) => {
                          const error = validatePriorityValue(value)
                          return error ? Promise.reject(new Error(error)) : Promise.resolve()
                        }
                      }
                    ]}
                  >
                    <InputNumber placeholder="Priority" precision={0} style={{ width: '100%' }} />
                  </Form.Item>
                  <Button className="btn ant-btn-custom" type="primary" htmlType="submit">
                    Save Task
                  </Button>
                </Form>
              ) : null}
              {events.length ? (
                <ul className="chat-list">
                  {events.map((event) => (
                    <li key={event.id} className="chat-item">
                      <div className="chat-header">
                        {event.from_status} -&gt; {event.to_status}
                      </div>
                      {event.reason?.trim() ? <div className="chat-text">{event.reason}</div> : null}
                      <div className="event-time">{new Date(event.created_at).toLocaleString()}</div>
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="empty-state">No events yet.</p>
              )}
            </>
          ) : (
            <p className="empty-state">Select a task to view status transitions.</p>
          )}
        </section>
      </div>

      <Modal
        title={projectBeingEdited ? `Edit Project: ${projectBeingEdited.name}` : 'Edit Project'}
        open={!!projectBeingEdited}
        onCancel={() => setProjectBeingEdited(null)}
        footer={null}
        destroyOnClose
      >
        <Form form={projectEditForm} layout="vertical" onFinish={onUpdateProject} className="stack-sm project-form">
          <Form.Item label="Name" name="name" rules={[{ required: true, whitespace: true, message: 'Name is required' }]}>
            <Input placeholder="Project name" />
          </Form.Item>
          <Form.Item label="Description" name="description">
            <Input.TextArea rows={4} placeholder="Project description" />
          </Form.Item>
          <Button className="btn ant-btn-custom" type="primary" htmlType="submit">
            Save Project
          </Button>
        </Form>
      </Modal>

      <Modal
        title="Delete Project"
        open={!!projectPendingDelete}
        onCancel={() => setProjectPendingDelete(null)}
        onOk={onConfirmDeleteProject}
        okText="Delete"
        okButtonProps={{ danger: true }}
      >
        <p>
          Delete <strong>{projectPendingDelete?.name}</strong>? This may fail if open tasks exist.
        </p>
      </Modal>

      <Modal
        title={transitionReasonRequired ? 'Revert Task' : 'Update Task Status'}
        open={!!transitionTargetTask && !!transitionToStatus}
        onCancel={() => {
          setTransitionTargetTask(null)
          setTransitionToStatus(null)
          setTransitionReasonRequired(false)
          setTransitionReason('')
        }}
        onOk={onConfirmTransition}
        okText="Submit"
      >
        <p>
          {transitionTargetTask?.status} -&gt; {transitionToStatus}
        </p>
        <div className="modal-field-label">Reason</div>
        <Input.TextArea
          rows={4}
          value={transitionReason}
          onChange={(event) => setTransitionReason(event.target.value)}
          placeholder={transitionReasonRequired ? 'Reason is required for rollback' : 'Reason (optional)'}
        />
      </Modal>
    </div>
  )
}
